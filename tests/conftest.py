import os
import sys
import tempfile
from pathlib import Path

import pytest
from werkzeug.test import Client

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import guida  # noqa: E402  (also puts prestami/ on sys.path)


@pytest.fixture(scope="session")
def site():
    """The whole site (Prestami at /, guide at /guida) on a temporary database."""
    handle, path = tempfile.mkstemp(suffix=".sqlite")
    os.close(handle)
    wsgi, prestami, guide = guida.build(database=path)
    prestami.config["TESTING"] = True
    yield wsgi, prestami
    os.unlink(path)


@pytest.fixture
def client(site):
    """A browser with its own cookies, after resetting the demo data."""
    wsgi, _ = site
    browser = Client(wsgi)
    assert browser.post("/guida/api/reset").status_code == 200
    return browser


def login(browser, username="fede"):
    response = browser.post("/login", data={"username": username, "password": "password123"})
    assert response.status_code == 302, "demo login failed"
