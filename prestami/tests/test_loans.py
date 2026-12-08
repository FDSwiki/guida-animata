"""Tests for the loan pages: create, see, and mark as returned."""

from datetime import date, timedelta

from db import get_db


def _setup_friends(client, auth):
    """fede (1) and giulia (2) are friends, marco (3) is a stranger.

    Ends logged in as fede.
    """
    auth.register("fede")
    auth.logout()
    auth.register("giulia")
    auth.logout()
    auth.register("marco")
    auth.logout()
    auth.login("fede")
    client.post("/friends/2/add")


def _object_form(**changes):
    """A valid form for lending an object to giulia; override any field."""
    form = {
        "category": "object",
        "title": "Umbrella",
        "quantity": "1",
        "borrower_type": "friend",
        "friend_id": "2",
        "due_date": (date.today() + timedelta(days=7)).isoformat(),
        "note": "The red one",
    }
    form.update(changes)
    return form


def _loan_count(app):
    with app.app_context():
        return get_db().execute("SELECT COUNT(*) FROM loans").fetchone()[0]


def test_create_object_loan_to_friend(app, client, auth):
    _setup_friends(client, auth)
    response = client.post("/loans/new", data=_object_form())
    assert response.status_code == 302

    assert "Umbrella" in client.get("/loans").get_data(as_text=True)

    # giulia sees it in her own list as "borrowed".
    auth.logout()
    auth.login("giulia")
    page = client.get("/loans").get_data(as_text=True)
    assert "Umbrella" in page
    assert "fede" in page


def test_create_money_loan_to_person_without_account(app, client, auth):
    _setup_friends(client, auth)
    client.post("/loans/new", data={
        "category": "money",
        "amount": "20,50",
        "reason": "Pizza",
        "borrower_type": "name",
        "borrower_name": "Grandma",
        "due_date": "",
    })
    with app.app_context():
        loan = get_db().execute("SELECT * FROM loans").fetchone()
    assert loan["amount_cents"] == 2050
    assert loan["title"] == "Pizza"
    assert loan["borrower_name"] == "Grandma"
    assert loan["borrower_id"] is None


def test_create_loan_validation(app, client, auth):
    _setup_friends(client, auth)
    yesterday = (date.today() - timedelta(days=1)).isoformat()

    bad_forms = [
        (_object_form(title=""), b"What did you lend?"),
        (_object_form(quantity="0"), b"at least 1"),
        (_object_form(due_date=yesterday), b"in the past"),
        (_object_form(friend_id="3"), b"not one of your friends"),  # marco
        ({"category": "money", "amount": "abc", "borrower_type": "name",
          "borrower_name": "Grandma"}, b"valid amount"),
        (_object_form(borrower_type="name", borrower_name=""), b"Who has it?"),
    ]
    for form, message in bad_forms:
        response = client.post("/loans/new", data=form)
        assert response.status_code == 200
        assert message in response.data

    assert _loan_count(app) == 0


def test_stranger_cannot_view_loan(client, auth):
    _setup_friends(client, auth)
    client.post("/loans/new", data=_object_form())
    auth.logout()
    auth.login("marco")
    assert client.get("/loans/1").status_code == 404


def test_borrower_can_view_but_cannot_return_loan(client, auth):
    _setup_friends(client, auth)
    client.post("/loans/new", data=_object_form())
    auth.logout()
    auth.login("giulia")
    assert client.get("/loans/1").status_code == 200
    assert client.post("/loans/1/return").status_code == 403


def test_return_loan_twice_is_harmless(app, client, auth):
    _setup_friends(client, auth)
    client.post("/loans/new", data=_object_form())

    first = client.post("/loans/1/return").get_json()
    second = client.post("/loans/1/return").get_json()

    assert first["ok"] is True
    assert second["returned_at"] == first["returned_at"]
    assert "Umbrella" in client.get("/loans").get_data(as_text=True)  # in history
