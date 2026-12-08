"""Tests for problems found in the final code review."""

import importlib
import sys

import pytest

from db import get_db


def _friends(client, auth):
    """fede (1) and giulia (2) are friends; logged in as fede."""
    auth.register("fede")
    auth.logout()
    auth.register("giulia")
    auth.logout()
    auth.login("fede")
    client.post("/friends/2/add")


@pytest.mark.parametrize(("field", "value", "message"), [
    ("quantity", "9" * 25, b"at most 999"),
    ("quantity", "²", b"at least 1"),       # a "superscript two"
    ("friend_id", "²", b"Who has it?"),
])
def test_huge_or_strange_numbers_give_a_field_error(app, client, auth, field, value, message):
    _friends(client, auth)
    form = {"category": "object", "title": "Book", "quantity": "1",
            "borrower_type": "friend", "friend_id": "2"}
    form[field] = value
    response = client.post("/loans/new", data=form)
    assert response.status_code == 200
    assert message in response.data


def test_huge_amount_gives_a_field_error(client, auth):
    _friends(client, auth)
    response = client.post("/loans/new", data={
        "category": "money", "amount": "9" * 25,
        "borrower_type": "name", "borrower_name": "Grandma",
    })
    assert response.status_code == 200
    assert b"valid amount" in response.data


def test_return_when_logged_out_answers_json_401(client, auth):
    _friends(client, auth)
    client.post("/loans/new", data={"category": "object", "title": "Book", "quantity": "1",
                                    "borrower_type": "friend", "friend_id": "2"})
    auth.logout()
    response = client.post("/loans/1/return", headers={"Accept": "application/json"})
    assert response.status_code == 401
    assert response.get_json()["ok"] is False


def test_session_cookie_is_same_site_lax(client, auth):
    response = auth.register("fede")
    assert "SameSite=Lax" in response.headers["Set-Cookie"]


def test_app_starts_when_rembg_exits_on_import(monkeypatch):
    """Without onnxruntime, rembg calls sys.exit() while being imported."""

    class ExitingFinder:
        def find_spec(self, name, path=None, target=None):
            if name == "rembg":
                raise SystemExit(1)
            return None

    import images
    monkeypatch.delitem(sys.modules, "rembg", raising=False)
    monkeypatch.setattr(sys, "meta_path", [ExitingFinder()] + sys.meta_path)
    try:
        reloaded = importlib.reload(images)
        assert reloaded.REMBG_AVAILABLE is False
    finally:
        monkeypatch.undo()
        importlib.reload(images)


def test_return_twice_keeps_the_first_date(app, client, auth):
    _friends(client, auth)
    client.post("/loans/new", data={"category": "object", "title": "Book", "quantity": "1",
                                    "borrower_type": "friend", "friend_id": "2"})
    with app.app_context():
        db = get_db()
        db.execute("UPDATE loans SET returned_at = '2026-01-01T10:00:00' WHERE id = 1")
        db.commit()
    result = client.post("/loans/1/return").get_json()
    assert result["returned_at"] == "2026-01-01T10:00:00"


def test_stranger_cannot_return_loan(client, auth):
    _friends(client, auth)
    client.post("/loans/new", data={"category": "object", "title": "Book", "quantity": "1",
                                    "borrower_type": "friend", "friend_id": "2"})
    auth.logout()
    auth.register("marco")
    assert client.post("/loans/1/return").status_code == 404
