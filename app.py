import hashlib
import json
import re
import urllib.request
from itsdangerous import URLSafeTimedSerializer, BadSignature
from discover_feed import get_photos
from dotenv import load_dotenv

load_dotenv()

import os
import secrets
import time
import stylist
import chat_history
from inspiration_photos import PHOTOS
from shopping import PRODUCTS, LOOK_PRODUCTS
import sqlite3
import io
from PIL import Image, ImageOps
from flask import send_file
from pathlib import Path

from flask import (
    Flask, render_template, request, redirect,
    url_for, flash, g, session, abort, jsonify
)
from flask_login import (
    LoginManager, UserMixin, login_user,
    logout_user, login_required, current_user
)
from werkzeug.security import (
    generate_password_hash, check_password_hash
)


CLOTHING = {
    "White T-Shirt": "👕",
    "Black Sweater": "🧥",
    "Blue Jeans": "👖",
    "Black Dress": "👗",
    "White Sneakers": "👟",
    "Black Boots": "🥾",
    "Beige Handbag": "👜",
    "Baseball Cap": "🧢",
    "Sunglasses": "🕶️",
}


SAMPLE_CATEGORIES = {
    "White T-Shirt": "Shirts", "Black Sweater": "Outerwear",
    "Blue Jeans": "Pants", "Black Dress": "Dresses",
    "White Sneakers": "Shoes", "Black Boots": "Shoes",
    "Beige Handbag": "Accessories", "Baseball Cap": "Accessories",
    "Sunglasses": "Accessories",
}

CATEGORIES = [
    "Shirts", "Pants", "Dresses", "Outerwear",
    "Shoes", "Accessories", "Other"
]


INSPIRATION = {
    "everyday": {
        "name": "Everyday Casual",
        "style": "Simple and comfortable",
        "items": ["White T-Shirt", "Blue Jeans", "White Sneakers"],
        "colors": ["#ffffff", "#7895b2", "#dedbd4"]
    },
    "minimalist": {
        "name": "Clean Girl Aesthetic",
        "style": "Minimal and effortless",
        "items": ["White T-Shirt", "Blue Jeans", "Beige Handbag"],
        "colors": ["#f5f0e8", "#d4c3ab", "#ffffff"]
    },
    "streetwear": {
        "name": "Streetwear",
        "style": "Relaxed and bold",
        "items": ["Black Sweater", "Blue Jeans", "Baseball Cap"],
        "colors": ["#242424", "#777777", "#7895b2"]
    },
    "date-night": {
        "name": "Date Night",
        "style": "Elegant and timeless",
        "items": ["Black Dress", "Black Boots", "Beige Handbag"],
        "colors": ["#242424", "#bca58b", "#6b3030"]
    },
    "weekend": {
        "name": "Weekend Essentials",
        "style": "Easy and laid-back",
        "items": ["White T-Shirt", "Blue Jeans", "Sunglasses"],
        "colors": ["#ffffff", "#a3b9cf", "#bca58b"]
    },
    "city": {
        "name": "City Chic",
        "style": "Modern and sophisticated",
        "items": ["Black Sweater", "Black Boots", "Beige Handbag"],
        "colors": ["#242424", "#c4b39c", "#eeeeee"]
    }
}


class User(UserMixin):
    def __init__(self, row):
        self.id = row["id"]
        self.username = row["username"]


def create_app(config=None):
    app = Flask(__name__)

    app.config.from_mapping(
        SECRET_KEY=os.environ.get("SECRET_KEY") or secrets.token_hex(32),
        DATABASE=str(Path(app.instance_path) / "closet.sqlite"),
    )

    app.config["MAX_CONTENT_LENGTH"] = 8 * 1024 * 1024

    if config:
        app.config.update(config)

    os.makedirs(app.instance_path, exist_ok=True)

    def db():
        if "db" not in g:
            g.db = sqlite3.connect(app.config["DATABASE"])
            g.db.row_factory = sqlite3.Row
            g.db.execute("PRAGMA foreign_keys = ON")
        return g.db

    @app.teardown_appcontext
    def close_db(error=None):
        connection = g.pop("db", None)
        if connection is not None:
            connection.close()

    with app.app_context():
        db().executescript("""
            CREATE TABLE IF NOT EXISTS stylist_messages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                role TEXT NOT NULL,
                content TEXT NOT NULL,
                outfits TEXT NOT NULL DEFAULT '[]',
                error INTEGER NOT NULL DEFAULT 0,
                created_at INTEGER NOT NULL
            );
            CREATE INDEX IF NOT EXISTS stylist_messages_user ON stylist_messages(user_id, id);
            CREATE TABLE IF NOT EXISTS stylist_leases (
                user_id INTEGER PRIMARY KEY,
                token TEXT NOT NULL,
                expires_at INTEGER NOT NULL
            );
            CREATE TABLE IF NOT EXISTS stylist_requests (
                user_id INTEGER NOT NULL,
                window INTEGER NOT NULL,
                count INTEGER NOT NULL DEFAULT 1,
                PRIMARY KEY (user_id, window)
            );

            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                password TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS clothing_photos (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                name TEXT NOT NULL,
                image BLOB NOT NULL,
                FOREIGN KEY(user_id) REFERENCES users(id)
            );

            CREATE TABLE IF NOT EXISTS outfits (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                name TEXT NOT NULL,
                items TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY(user_id) REFERENCES users(id)
            );
        """)
        db().commit()

    with app.app_context():
        columns = {
            row["name"] for row in
            db().execute("PRAGMA table_info(clothing_photos)")
        }
        if "category" not in columns:
            db().execute(
                "ALTER TABLE clothing_photos ADD COLUMN category TEXT NOT NULL DEFAULT 'Other'"
            )
            db().commit()

    with app.app_context():
        outfit_columns = {row["name"] for row in db().execute("PRAGMA table_info(outfits)")}
        if "inspiration_id" not in outfit_columns:
            db().execute("ALTER TABLE outfits ADD COLUMN inspiration_id TEXT")
            db().commit()

    with app.app_context():
        cols = {r['name'] for r in db().execute('PRAGMA table_info(users)')}
        for name in ('email', 'pending_email'):
            if name not in cols:
                db().execute(f'ALTER TABLE users ADD COLUMN {name} TEXT')
        db().execute('CREATE UNIQUE INDEX IF NOT EXISTS users_email_unique ON users(email)')
        db().execute('CREATE TABLE IF NOT EXISTS recovery_limits (bucket TEXT PRIMARY KEY, count INTEGER NOT NULL)')
        db().commit()

    def normalize_email(value):
        value = value.strip().lower()
        return value if len(value) <= 254 and re.fullmatch(r'[^\s@]+@[^\s@]+\.[^\s@]+', value) else None

    def recovery_allowed(kind, identity):
        window = int(time.time()) // 900
        bucket = str(window) + ':' + hashlib.sha256((kind + ':' + identity).encode()).hexdigest()
        c = db()
        c.execute("DELETE FROM recovery_limits WHERE CAST(substr(bucket,1,instr(bucket,':')-1) AS INTEGER) < ?", (window-1,))
        row = c.execute('INSERT INTO recovery_limits VALUES (?,1) ON CONFLICT(bucket) DO UPDATE SET count=count+1 WHERE count<5 RETURNING count', (bucket,)).fetchone()
        c.commit()
        return row is not None

    def recovery_token(row, purpose, email):
        return URLSafeTimedSerializer(app.secret_key, salt=purpose).dumps([row['id'], email, hashlib.sha256(row['password'].encode()).hexdigest()])

    def read_recovery(token, purpose):
        try:
            uid, email, fingerprint = URLSafeTimedSerializer(app.secret_key, salt=purpose).loads(token, max_age=1800)
        except (BadSignature, ValueError, TypeError):
            return None
        row = db().execute('SELECT * FROM users WHERE id=?', (uid,)).fetchone()
        field = 'email' if purpose == 'reset' else 'pending_email'
        if row and row[field] == email and secrets.compare_digest(hashlib.sha256(row['password'].encode()).hexdigest(), fingerprint):
            return row
        return None

    def send_recovery(row, purpose, email):
        key = os.environ.get('RESEND_API_KEY')
        sender = os.environ.get('MAIL_FROM')
        base = os.environ.get('PUBLIC_BASE_URL', '').rstrip('/')
        if not key or not sender or not base.startswith('https://'):
            return False
        endpoint = 'reset_password' if purpose == 'reset' else 'verify_email'
        link = base + url_for(endpoint, token=recovery_token(row, purpose, email))
        subject = 'Reset your Digital Closet password' if purpose == 'reset' else 'Verify your Digital Closet email'
        payload = json.dumps({'from': sender, 'to': [email], 'subject': subject, 'text': subject + ': ' + link + '\nThis link expires in 30 minutes. Ignore this email if you did not request it.'}).encode()
        req = urllib.request.Request('https://api.resend.com/emails', data=payload, headers={'Authorization': 'Bearer '+key, 'Content-Type':'application/json', 'User-Agent':'DigitalCloset/1.0'})
        try:
            with urllib.request.urlopen(req, timeout=10):
                return True
        except OSError:
            app.logger.warning('Recovery email delivery failed')
            return False


    with app.app_context():
        user_columns = {
            row["name"] for row in
            db().execute("PRAGMA table_info(users)")
        }

        if "email" not in user_columns:
            db().execute(
                "ALTER TABLE users ADD COLUMN email TEXT"
            )

        if "email_verified" not in user_columns:
            db().execute(
                "ALTER TABLE users ADD COLUMN email_verified INTEGER NOT NULL DEFAULT 0"
            )

        db().execute(
            "CREATE UNIQUE INDEX IF NOT EXISTS users_email_unique "
            "ON users(email COLLATE NOCASE)"
        )

        db().commit()

    login_manager = LoginManager(app)
    login_manager.login_view = "login"

    @login_manager.user_loader
    def load_user(user_id):
        row = db().execute(
            "SELECT * FROM users WHERE id = ?", (user_id,)
        ).fetchone()
        return User(row) if row else None

    @app.context_processor
    def csrf_context():
        if "csrf_token" not in session:
            session["csrf_token"] = secrets.token_hex(32)
        return {"csrf_token": session["csrf_token"], "stylist_configured": bool(os.environ.get("GEMINI_API_KEY"))}

    @app.before_request
    def check_csrf():
        if request.method == "POST":
            expected = session.get("csrf_token", "")
            supplied = request.form.get("csrf_token", "") or request.headers.get("X-CSRF-Token", "")
            if not expected or not secrets.compare_digest(expected, supplied):
                abort(400)

    @app.after_request
    def private_response(response):
        if request.endpoint != "static" and current_user.is_authenticated:
            response.headers["Cache-Control"] = "private, no-store"
        return response

    @app.route("/")
    def index():
        if current_user.is_authenticated:
            return redirect(url_for("closet"))
        return redirect(url_for("login"))

    @app.route("/register", methods=["GET", "POST"])
    def register():
        if request.method == "POST":
            username = request.form.get("username", "").strip()
            password = request.form.get("password", "")
            email = request.form.get("email", "").strip().lower()

            if (
                email.count("@") != 1
                or not all(email.split("@"))
                or any(c.isspace() for c in email)
                or len(email) > 254
            ):
                flash("Enter a valid email address.")
                return render_template("register.html")

            if not username or len(username) > 50 or len(password) < 8:
                flash("Enter a username and a password of at least 8 characters.")
                return render_template("register.html")

            email = normalize_email(request.form.get('email', ''))
            if not email:
                flash('Enter a valid email address.')
                return render_template('register.html')
            try:
                cursor = db().execute(
                    "INSERT INTO users (username, password, pending_email) VALUES (?, ?, ?)",
                    (username, generate_password_hash(password), email)
                )
                db().commit()
            except sqlite3.IntegrityError:
                flash("That username or email is already registered.")
                return render_template("register.html")

            row = db().execute('SELECT * FROM users WHERE id=?', (cursor.lastrowid,)).fetchone()
            sent = recovery_allowed('verify', email) and recovery_allowed('verify-ip', request.remote_addr or '') and send_recovery(row, 'verify', email)
            flash('Account created. Check your email to verify it.' if sent else 'Account created. Email verification is not complete; retry from Account settings.')
            return redirect(url_for("login"))

        return render_template("register.html")

    @app.route("/login", methods=["GET", "POST"])
    def login():
        if request.method == "POST":
            username = request.form.get("username", "").strip()
            password = request.form.get("password", "")

            row = db().execute(
                "SELECT * FROM users WHERE username = ?", (username,)
            ).fetchone()

            if row and check_password_hash(row["password"], password):
                session.clear()
                login_user(User(row))
                return redirect(url_for("closet"))

            flash("Incorrect username or password.")

        return render_template("login.html")

    @app.route('/forgot-password', methods=['GET','POST'])
    def forgot_password():
        if request.method == 'POST':
            email = normalize_email(request.form.get('email',''))
            if email and recovery_allowed('reset-ip', request.remote_addr or '') and recovery_allowed('reset-email', email):
                row = db().execute('SELECT * FROM users WHERE email=?', (email,)).fetchone()
                if row:
                    send_recovery(row, 'reset', email)
            flash('If a verified account exists, a reset link will be sent when email delivery is available.')
            return redirect(url_for('login'))
        return render_template('forgot_password.html')

    @app.route('/reset-password/<token>', methods=['GET','POST'])
    def reset_password(token):
        row = read_recovery(token, 'reset')
        if not row:
            flash('This link is invalid or expired.')
            return redirect(url_for('forgot_password'))
        if request.method == 'POST':
            password = request.form.get('password','')
            if not 8 <= len(password) <= 128 or password != request.form.get('confirm',''):
                flash('Use matching passwords of 8–128 characters.')
            else:
                result = db().execute('UPDATE users SET password=?, pending_email=NULL WHERE id=? AND password=? AND email=?', (generate_password_hash(password), row['id'], row['password'], row['email']))
                db().commit()
                if result.rowcount:
                    logout_user()
                    session.clear()
                    flash('Password reset. Please sign in.')
                    return redirect(url_for('login'))
                abort(400)
        return render_template('reset_password.html')

    @app.route('/verify-email/<token>', methods=['GET','POST'])
    def verify_email(token):
        row = read_recovery(token, 'verify')
        if not row:
            flash('Verification link invalid or expired.')
            return redirect(url_for('login'))
        if request.method == 'POST':
            try:
                result = db().execute('UPDATE users SET email=pending_email, pending_email=NULL WHERE id=? AND pending_email=? AND password=?', (row['id'], row['pending_email'], row['password']))
                db().commit()
                flash('Email verified.' if result.rowcount else 'Verification link expired.')
            except sqlite3.IntegrityError:
                db().rollback()
                flash('This email cannot be attached to this account.')
            return redirect(url_for('login'))
        return render_template('verify_email.html')

    @app.post('/logout')
    @login_required
    def logout():
        logout_user()
        session.clear()
        return redirect(url_for("login"))

    @app.route("/closet", methods=["GET", "POST"])
    @login_required
    def closet():
        if request.method == "POST":
            name = request.form.get("name", "").strip()
            items = request.form.getlist("items")

            photos = db().execute(
                "SELECT id FROM clothing_photos WHERE user_id = ?",
                (current_user.id,)
            ).fetchall()
            allowed = set(CLOTHING) | {
                f"photo:{photo['id']}" for photo in photos
            }

            if (
                not name or len(name) > 100 or not items
                or any(item not in allowed for item in items)
            ):
                flash("Enter an outfit name and select valid clothing items.")
            else:
                db().execute(
                    "INSERT INTO outfits (user_id, name, items) VALUES (?, ?, ?)",
                    (current_user.id, name, ", ".join(dict.fromkeys(items)))
                )
                db().commit()
                flash("Your outfit has been saved!")
                return redirect(url_for("history"))

        photos = db().execute(
            "SELECT id, name, category FROM clothing_photos WHERE user_id = ?",
            (current_user.id,)
        ).fetchall()
        return render_template(
            "closet.html", clothing=CLOTHING, photos=photos, categories=CATEGORIES,
            sample_categories=SAMPLE_CATEGORIES
        )

    @app.post("/upload")
    @login_required
    def upload_clothing():
        name = request.form.get("name", "").strip()
        photo = request.files.get("photo")
        category = request.form.get("category", "Other")

        if category not in CATEGORIES:
            flash("Please select a valid category.")
            return redirect(url_for("closet"))

        if not name or len(name) > 100 or not photo:
            flash("Enter a clothing name and choose a photo.")
            return redirect(url_for("closet"))

        try:
            with Image.open(photo.stream) as image:
                if image.format not in {"JPEG", "PNG", "WEBP"}:
                    raise ValueError("Unsupported image")
                if image.width * image.height > 25000000:
                    raise ValueError("Image too large")
                image = ImageOps.exif_transpose(image)
                image.thumbnail((800, 800))
                output = io.BytesIO()
                image.convert("RGB").save(output, format="JPEG")
        except (OSError, ValueError, Image.DecompressionBombError):
            flash("Please upload a valid JPEG, PNG or WEBP image.")
            return redirect(url_for("closet"))

        db().execute(
            "INSERT INTO clothing_photos (user_id, name, image, category) VALUES (?, ?, ?, ?)",
            (current_user.id, name, output.getvalue(), category)
        )
        db().commit()
        flash("Your clothing photo has been added!")
        return redirect(url_for("closet"))

    @app.post("/clothing/delete/<int:photo_id>")
    @login_required
    def delete_clothing(photo_id):
        photo = db().execute(
            "SELECT * FROM clothing_photos WHERE id = ? AND user_id = ?",
            (photo_id, current_user.id)
        ).fetchone()

        if photo is None:
            abort(404)

        outfits = db().execute(
            "SELECT id, items FROM outfits WHERE user_id = ?",
            (current_user.id,)
        ).fetchall()

        for outfit in outfits:
            items = outfit["items"].split(", ")
            items = [
                "Removed clothing: " + photo["name"].replace(", ", " ")
                if item == f"photo:{photo_id}" else item
                for item in items
            ]
            db().execute(
                "UPDATE outfits SET items = ? WHERE id = ? AND user_id = ?",
                (", ".join(items), outfit["id"], current_user.id)
            )

        db().execute(
            "DELETE FROM clothing_photos WHERE id = ? AND user_id = ?",
            (photo_id, current_user.id)
        )
        db().commit()
        flash("Clothing removed from your closet.")
        return redirect(url_for("closet"))

    @app.get("/photo/<int:photo_id>")
    @login_required
    def clothing_photo(photo_id):
        photo = db().execute(
            "SELECT image FROM clothing_photos WHERE id = ? AND user_id = ?",
            (photo_id, current_user.id)
        ).fetchone()

        if photo is None:
            abort(404)

        response = send_file(
            io.BytesIO(photo["image"]),
            mimetype="image/jpeg"
        )
        response.headers["Cache-Control"] = "private, no-store"
        return response

    @app.route("/history")
    @login_required
    def history():
        outfits = db().execute(
            "SELECT * FROM outfits WHERE user_id = ? ORDER BY id DESC",
            (current_user.id,)
        ).fetchall()

        photos = db().execute(
            "SELECT id, name, category FROM clothing_photos WHERE user_id = ?",
            (current_user.id,)
        ).fetchall()
        photo_map = {f"photo:{p['id']}": p for p in photos}
        return render_template(
            "history.html", outfits=outfits, photo_map=photo_map, inspiration_photos=PHOTOS
        )

    @app.post("/delete/<int:outfit_id>")
    @login_required
    def delete_outfit(outfit_id):
        result = db().execute(
            "DELETE FROM outfits WHERE id = ? AND user_id = ?",
            (outfit_id, current_user.id)
        )
        db().commit()

        if result.rowcount == 0:
            abort(404)

        flash("Outfit deleted.")
        return redirect(url_for("history"))

    @app.get("/discover")
    @login_required
    def discover():
        return render_template(
            "discover.html",
            inspiration=INSPIRATION,
            photos=PHOTOS,
            clothing=CLOTHING
        )


    @app.get("/api/discover")
    @login_required
    def discover_api():
        style = request.args.get("style", "all")
        search = request.args.get("search", "")[:100]
        page = request.args.get("page", 1, type=int)

        try:
            return jsonify(get_photos(style, max(1, page), search))
        except Exception:
            return jsonify(error="Unable to load more outfits right now."), 503

    @app.get("/discover/<look_id>")
    @login_required
    def discover_look(look_id):
        look = INSPIRATION.get(look_id)
        if look is None or look_id not in LOOK_PRODUCTS:
            abort(404)
        return render_template("look.html", look_id=look_id, look=look,
                               photo=PHOTOS[look_id],
                               products=[PRODUCTS[key] for key in LOOK_PRODUCTS[look_id]])

    @app.get("/stylist")
    @login_required
    def outfit_stylist():
        return render_template("stylist.html", configured=bool(os.environ.get("GEMINI_API_KEY")))

    @app.get("/stylist/thread")
    @login_required
    def stylist_thread():
        return jsonify(chat_history.read(db(), current_user.id))

    @app.post("/stylist/chat")
    @login_required
    def stylist_chat():
        data = request.get_json(silent=True)
        if not isinstance(data, dict):
            return jsonify(error="Send a styling question."), 400
        prompt = data.get("message")
        conversation = data.get("conversation", [])
        if (not isinstance(prompt, str) or not 1 <= len(prompt.strip()) <= 1200
                or not isinstance(conversation, list) or len(conversation) > 6):
            return jsonify(error="Enter a question of up to 1,200 characters."), 400
        for turn in conversation:
            if (not isinstance(turn, dict) or turn.get("role") not in ("user", "assistant")
                    or not isinstance(turn.get("content"), str) or len(turn["content"]) > 2000):
                return jsonify(error="Please start a new conversation."), 400
        if not os.environ.get("GEMINI_API_KEY"):
            return jsonify(error="The outfit assistant is waiting for its Google Gemini connection."), 503
        window = int(time.time()) // 60
        connection = db()
        row = connection.execute(
            """INSERT INTO stylist_requests (user_id, window, count) VALUES (?, ?, 1)
            ON CONFLICT(user_id, window) DO UPDATE SET count = count + 1
            WHERE count < 5 RETURNING count""", (current_user.id, window)
        ).fetchone()
        connection.execute("DELETE FROM stylist_requests WHERE window < ?", (window - 60,))
        connection.commit()
        if row is None:
            return jsonify(error="You've sent five requests this minute. Please wait a moment."), 429
        photos = connection.execute(
            "SELECT id, name, category FROM clothing_photos WHERE user_id = ? ORDER BY id DESC LIMIT 100",
            (current_user.id,),
        ).fetchall()
        wardrobe = [{"id": f"photo:{photo['id']}", "name": photo["name"],
                     "category": photo["category"], "source": "your closet"} for photo in photos]
        wardrobe.extend({"id": name, "name": name, "category": "sample", "source": "sample piece"}
                        for name in CLOTHING)
        started = chat_history.start(connection, current_user.id, prompt.strip(), conversation)
        if started is None:
            return jsonify(error="Your stylist is still answering. Please wait a moment."), 409
        token, message_id, conversation = started
        try:
            result = stylist.suggest(prompt.strip(), wardrobe, conversation)
            for outfit in result["outfits"]:
                for item in outfit["items"]:
                    if item["id"].startswith("photo:"):
                        item["image"] = url_for("clothing_photo", photo_id=int(item["id"].split(":")[1]))
            chat_history.finish(connection, current_user.id, message_id, result=result)
            return jsonify(result)
        except stylist.StylistUnavailable as error:
            chat_history.finish(connection, current_user.id, message_id, error=str(error))
            return jsonify(error=str(error)), 503
        finally:
            chat_history.release(connection, current_user.id, token)

    @app.post("/discover/save/<look_id>")
    @login_required
    def save_inspiration(look_id):
        look = INSPIRATION.get(look_id)

        if look is None:
            abort(404)

        db().execute(
            "INSERT INTO outfits (user_id, name, items, inspiration_id) VALUES (?, ?, ?, ?)",
            (
                current_user.id,
                look["name"],
                ", ".join(look["items"]),
                look_id
            )
        )
        db().commit()
        flash("Inspiration saved to your outfits!")
        return redirect(url_for("history"))

    @app.route("/account", methods=["GET", "POST"])
    @login_required
    def account():
        row = db().execute('SELECT * FROM users WHERE id=?', (current_user.id,)).fetchone()
        def account_page():
            return render_template('account.html', account_email=row['pending_email'] or row['email'], email_verified=bool(row['email'] and not row['pending_email']))
        if request.method == "POST":
            username = request.form.get("username", "").strip()

            if not username or len(username) > 50:
                flash("Enter a valid username.")
                return account_page()

            current_password = request.form.get("current_password", "")
            new_password = request.form.get("new_password", "")

            row = db().execute(
                "SELECT * FROM users WHERE id = ?",
                (current_user.id,)
            ).fetchone()

            password_hash = row["password"]

            email_input = request.form.get('email', '').strip()
            email = normalize_email(email_input) if email_input else None
            if email_input and not email:
                flash('Enter a valid email address.')
                return account_page()
            change_email = bool(email and email != row['email'])
            if change_email and not check_password_hash(password_hash, current_password):
                flash('Enter your current password to verify or change your email.')
                return account_page()
            if new_password:
                if not check_password_hash(password_hash, current_password):
                    flash("Current password is incorrect.")
                    return account_page()

                if len(new_password) < 8:
                    flash("New password must be at least 8 characters.")
                    return account_page()

                password_hash = generate_password_hash(new_password)

            try:
                db().execute(
                    "UPDATE users SET username = ?, password = ? WHERE id = ?",
                    (username, password_hash, current_user.id)
                )
                if change_email:
                    db().execute('UPDATE users SET pending_email=? WHERE id=?', (email, current_user.id))
                elif new_password:
                    db().execute('UPDATE users SET pending_email=NULL WHERE id=?', (current_user.id,))
                db().commit()
                if change_email:
                    updated = db().execute('SELECT * FROM users WHERE id=?', (current_user.id,)).fetchone()
                    sent = recovery_allowed('verify', email) and recovery_allowed('verify-ip', request.remote_addr or '') and send_recovery(updated, 'verify', email)
                    flash('Check your email to verify it.' if sent else 'Email not verified yet. Retry later.')
                flash("Account updated successfully.")
                return redirect(url_for("account"))
            except sqlite3.IntegrityError:
                flash("That username is already taken.")

        return account_page()

    return app


if __name__ == "__main__":
    create_app().run(port=5000)
