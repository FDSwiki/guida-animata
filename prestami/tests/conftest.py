"""
Shared test fixtures.

Every test gets a brand new app connected to a temporary database,
so tests never touch the real data and never influence each other.
"""

import os
import sys
import tempfile

import pytest

# Make "import app" work when pytest is started from the project folder.
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app import create_app  # noqa: E402
from db import init_db  # noqa: E402


@pytest.fixture
def app():
    """A test app with an empty database and a temporary upload folder."""
    db_fd, db_path = tempfile.mkstemp(suffix=".sqlite")
    upload_dir = tempfile.mkdtemp()

    app = create_app({
        "TESTING": True,
        "SECRET_KEY": "test",
        "DATABASE": db_path,
        "UPLOAD_FOLDER": upload_dir,
    })

    with app.app_context():
        init_db()

    yield app

    os.close(db_fd)
    os.unlink(db_path)


@pytest.fixture
def client(app):
    """A fake browser that sends requests to the test app."""
    return app.test_client()


class AuthActions:
    """Small helper to register and log in users from tests."""

    def __init__(self, client):
        self._client = client

    def register(self, username="fede", password="password123"):
        return self._client.post("/register", data={
            "username": username,
            "password": password,
            "confirm": password,
        })

    def login(self, username="fede", password="password123"):
        return self._client.post("/login", data={
            "username": username,
            "password": password,
        })

    def logout(self):
        return self._client.post("/logout")


@pytest.fixture
def auth(client):
    return AuthActions(client)
