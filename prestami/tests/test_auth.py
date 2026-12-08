"""Tests for accounts: register, login, logout and protected pages."""

import pytest


def test_register_and_login(client, auth):
    response = auth.register("fede", "password123")
    # After registering you are logged in and sent to your loans.
    assert response.status_code == 302
    assert response.headers["Location"].endswith("/loans")
    with client.session_transaction() as session:
        assert session["user_id"] == 1


def test_register_duplicate_username_case_insensitive(client, auth):
    auth.register("Marco", "password123")
    auth.logout()
    response = auth.register("marco", "password123")
    assert response.status_code == 200
    assert b"already taken" in response.data


@pytest.mark.parametrize(("username", "password", "confirm", "message"), [
    ("ab", "password123", "password123", b"3 to 20 characters"),
    ("bad name!", "password123", "password123", b"letters, numbers"),
    ("fede", "short", "short", b"at least 8 characters"),
    ("fede", "password123", "password124", b"do not match"),
])
def test_register_validation(client, username, password, confirm, message):
    response = client.post("/register", data={
        "username": username, "password": password, "confirm": confirm,
    })
    assert response.status_code == 200
    assert message in response.data


def test_login_wrong_password(client, auth):
    auth.register("fede", "password123")
    auth.logout()
    response = auth.login("fede", "wrong-password")
    assert response.status_code == 200
    assert b"Wrong username or password" in response.data


def test_login_required_redirects(client):
    response = client.get("/loans")
    assert response.status_code == 302
    assert "/login" in response.headers["Location"]


def test_logout_clears_session(client, auth):
    auth.register("fede", "password123")
    auth.logout()
    with client.session_transaction() as session:
        assert "user_id" not in session
