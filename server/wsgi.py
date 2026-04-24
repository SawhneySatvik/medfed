"""WSGI entrypoint — used by `flask run` and gunicorn."""

from app import create_app

app = create_app()
