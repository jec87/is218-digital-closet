"""Private account-scoped chat storage and one in-flight request per user."""

import json
import secrets
import time


def start(connection, user_id, prompt, fallback):
    now = int(time.time())
    token = secrets.token_hex(16)
    lease = connection.execute(
        """INSERT INTO stylist_leases (user_id, token, expires_at) VALUES (?, ?, ?)
        ON CONFLICT(user_id) DO UPDATE SET token=excluded.token, expires_at=excluded.expires_at
        WHERE stylist_leases.expires_at <= ? RETURNING token""",
        (user_id, token, now + 65, now),
    ).fetchone()
    if lease is None:
        connection.commit()
        return None
    rows = connection.execute(
        "SELECT role, content FROM stylist_messages WHERE user_id=? AND error=0 ORDER BY id DESC LIMIT 6",
        (user_id,),
    ).fetchall()
    conversation = [dict(row) for row in reversed(rows)] or fallback
    message = connection.execute(
        "INSERT INTO stylist_messages (user_id, role, content, created_at) VALUES (?, 'user', ?, ?)",
        (user_id, prompt, now),
    ).lastrowid
    connection.commit()
    return token, message, conversation


def finish(connection, user_id, message_id, result=None, error=None):
    if error:
        connection.execute(
            "UPDATE stylist_messages SET error=1 WHERE id=? AND user_id=?",
            (message_id, user_id),
        )
    connection.execute(
        "INSERT INTO stylist_messages (user_id, role, content, outfits, error, created_at) VALUES (?, 'assistant', ?, ?, ?, ?)",
        (
            user_id,
            error or result["reply"],
            json.dumps(result["outfits"] if result else []),
            int(bool(error)),
            int(time.time()),
        ),
    )
    connection.commit()


def release(connection, user_id, token):
    connection.execute(
        "DELETE FROM stylist_leases WHERE user_id=? AND token=?", (user_id, token)
    )
    connection.commit()


def read(connection, user_id):
    rows = connection.execute(
        "SELECT id, role, content, outfits, error, created_at FROM stylist_messages WHERE user_id=? ORDER BY id DESC LIMIT 40",
        (user_id,),
    ).fetchall()
    messages = []
    for row in reversed(rows):
        item = dict(row)
        item["outfits"] = json.loads(item["outfits"])
        messages.append(item)
    lease = connection.execute(
        "SELECT expires_at FROM stylist_leases WHERE user_id=?", (user_id,)
    ).fetchone()
    return {
        "messages": messages,
        "pending": bool(lease and lease["expires_at"] > int(time.time())),
    }
