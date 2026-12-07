import os
import secrets
import sqlite3
import io
from PIL import Image, ImageOps
from flask import send_file
from pathlib import Path

from flask import (
    Flask, render_template, request, redirect,
    url_for, flash, g, session, abort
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
        return {"csrf_token": session["csrf_token"]}

    @app.before_request
    def check_csrf():
        if request.method == "POST":
            expected = session.get("csrf_token", "")
            supplied = request.form.get("csrf_token", "")
            if not expected or not secrets.compare_digest(expected, supplied):
                abort(400)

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

            if not username or len(username) > 50 or len(password) < 8:
                flash("Enter a username and a password of at least 8 characters.")
                return render_template("register.html")

            try:
                db().execute(
                    "INSERT INTO users (username, password) VALUES (?, ?)",
                    (username, generate_password_hash(password))
                )
                db().commit()
            except sqlite3.IntegrityError:
                flash("That username is already taken.")
                return render_template("register.html")

            flash("Account created. Please sign in.")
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

    @app.post("/logout")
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
            "SELECT id, name FROM clothing_photos WHERE user_id = ?",
            (current_user.id,)
        ).fetchall()
        return render_template(
            "closet.html", clothing=CLOTHING, photos=photos
        )

    @app.post("/upload")
    @login_required
    def upload_clothing():
        name = request.form.get("name", "").strip()
        photo = request.files.get("photo")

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
            "INSERT INTO clothing_photos (user_id, name, image) VALUES (?, ?, ?)",
            (current_user.id, name, output.getvalue())
        )
        db().commit()
        flash("Your clothing photo has been added!")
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
            "SELECT id, name FROM clothing_photos WHERE user_id = ?",
            (current_user.id,)
        ).fetchall()
        photo_map = {f"photo:{p['id']}": p for p in photos}
        return render_template(
            "history.html", outfits=outfits, photo_map=photo_map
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

    @app.route("/account", methods=["GET", "POST"])
    @login_required
    def account():
        if request.method == "POST":
            username = request.form.get("username", "").strip()

            if not username or len(username) > 50:
                flash("Enter a valid username.")
                return render_template("account.html")

            try:
                db().execute(
                    "UPDATE users SET username = ? WHERE id = ?",
                    (username, current_user.id)
                )
                db().commit()
                flash("Account updated successfully.")
                return redirect(url_for("account"))
            except sqlite3.IntegrityError:
                flash("That username is already taken.")

        return render_template("account.html")

    return app


if __name__ == "__main__":
    create_app().run(port=5000)
