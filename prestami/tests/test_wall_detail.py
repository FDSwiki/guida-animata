"""Opening a loan from the Wall of Shame."""

from db import get_db


def _three_friends_and_a_late_loan(app, client, auth):
    """fede (1), giulia (2), marco (3): all friends. giulia lent marco a late book."""
    for name in ("fede", "giulia", "marco", "luca"):
        auth.register(name)
        auth.logout()
    auth.login("giulia")
    client.post("/friends/1/add")
    client.post("/friends/3/add")
    auth.logout()
    auth.login("fede")
    client.post("/friends/3/add")
    with app.app_context():
        db = get_db()
        db.execute(
            "INSERT INTO loans (lender_id, borrower_id, category, title, quantity, due_date)"
            " VALUES (2, 3, 'object', 'Late book', 1, '2026-01-01')"
        )
        db.commit()


def test_wall_note_links_to_the_loan(app, client, auth):
    _three_friends_and_a_late_loan(app, client, auth)
    page = client.get("/wall").get_data(as_text=True)
    assert 'href="/loans/1?back=wall"' in page


def test_friend_of_both_can_open_a_wall_loan(app, client, auth):
    _three_friends_and_a_late_loan(app, client, auth)
    response = client.get("/loans/1?back=wall")
    assert response.status_code == 200
    page = response.get_data(as_text=True)
    assert "<strong>giulia</strong> lent it to <strong>marco</strong>" in page
    assert "Mark as returned" not in page
    assert 'href="/wall"' in page          # the back link goes to the wall


def test_friend_of_both_cannot_return_it(app, client, auth):
    _three_friends_and_a_late_loan(app, client, auth)
    assert client.post("/loans/1/return").status_code == 403


def test_friend_of_only_one_still_gets_404(app, client, auth):
    _three_friends_and_a_late_loan(app, client, auth)
    auth.logout()
    auth.login("luca")
    client.post("/friends/2/add")          # luca knows giulia, not marco
    assert client.get("/loans/1").status_code == 404
