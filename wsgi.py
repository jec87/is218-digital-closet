"""Serve the repository's Flask application under its public demo path."""
import os

from werkzeug.middleware.dispatcher import DispatcherMiddleware
from werkzeug.wrappers import Response

from app import create_app

closet = create_app({
    "SESSION_COOKIE_NAME": "digital_closet_session",
    "SESSION_COOKIE_PATH": "/digital-closet",
    "SESSION_COOKIE_SECURE": True,
    "SESSION_COOKIE_HTTPONLY": True,
    "SESSION_COOKIE_SAMESITE": "Lax",
})
if not os.environ.get("SECRET_KEY"):
    raise RuntimeError("Set a persistent SECRET_KEY before starting the hosted app.")

application = DispatcherMiddleware(
    Response("Page not found", status=404),
    {"/digital-closet": closet},
)
