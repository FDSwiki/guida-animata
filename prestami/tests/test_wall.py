"""Tests for the Wall of Shame: who appears on it, and the stats on top."""

from datetime import date, timedelta

from db import get_db
from loans import my_stats, wall_loans

TODAY = date(2027, 1, 10)


def _days(offset):
    """A date relative to TODAY, as text for the database."""
    return (TODAY + timedelta(days=offset)).isoformat()


def _make_people(db):
    """me (1), friend_a (2), friend_b (3), stranger (4).

    me is friends with friend_a and friend_b, not with stranger.
    """
    for name in ("me", "friend_a", "friend_b", "stranger"):
        db.execute("INSERT INTO users (username, password_hash) VALUES (?, 'x')", (name,))
    for a, b in ((1, 2), (1, 3)):
        db.execute("INSERT INTO friendships (user_id, friend_id) VALUES (?, ?), (?, ?)",
                   (a, b, b, a))


def _loan(db, lender, borrower=None, name=None, due=-5, returned=False, title="Thing"):
    """Insert an object loan and return its id."""
    cursor = db.execute(
        "INSERT INTO loans (lender_id, borrower_id, borrower_name, category, title,"
        " quantity, due_date, returned_at) VALUES (?, ?, ?, 'object', ?, 1, ?, ?)",
        (lender, borrower, name, title, _days(due), "2027-01-01" if returned else None),
    )
    return cursor.lastrowid


def _wall_titles(app):
    with app.app_context():
        return [loan["title"] for loan in wall_loans(get_db(), 1, TODAY)]


def test_wall_includes_my_overdue_loans(app):
    with app.app_context():
        db = get_db()
        _make_people(db)
        _loan(db, 1, borrower=2, due=-3, title="lent to friend")
        _loan(db, 2, borrower=1, due=-10, title="borrowed from friend")
        _loan(db, 1, name="Grandma", due=-1, title="lent to grandma")
        db.commit()
    # Most days late first.
    assert _wall_titles(app) == ["borrowed from friend", "lent to friend", "lent to grandma"]


def test_wall_includes_overdue_between_two_friends(app):
    with app.app_context():
        db = get_db()
        _make_people(db)
        _loan(db, 2, borrower=3, due=-4, title="between friends")
        db.commit()
    assert _wall_titles(app) == ["between friends"]


def test_wall_excludes_friend_loan_to_stranger(app):
    with app.app_context():
        db = get_db()
        _make_people(db)
        _loan(db, 2, borrower=4, due=-4, title="friend to stranger")
        _loan(db, 2, name="Somebody", due=-4, title="friend to a name")
        db.commit()
    assert _wall_titles(app) == []


def test_wall_excludes_returned_and_not_overdue(app):
    with app.app_context():
        db = get_db()
        _make_people(db)
        _loan(db, 1, borrower=2, due=-4, returned=True, title="returned")
        _loan(db, 1, borrower=2, due=0, title="due today")
        _loan(db, 1, borrower=2, due=5, title="not yet")
        db.commit()
    assert _wall_titles(app) == []


def test_wall_tilt_is_deterministic(app):
    with app.app_context():
        db = get_db()
        _make_people(db)
        _loan(db, 1, borrower=2, due=-4)
        db.commit()
        first = wall_loans(db, 1, TODAY)[0]["tilt"]
        second = wall_loans(db, 1, TODAY)[0]["tilt"]
    assert first == second
    assert -4 <= first <= 4


def test_wall_item_has_names_and_days_late(app):
    with app.app_context():
        db = get_db()
        _make_people(db)
        _loan(db, 1, borrower=2, due=-47)
        db.commit()
        item = wall_loans(db, 1, TODAY)[0]
    assert item["lender_name"] == "me"
    assert item["borrower_display"] == "friend_a"
    assert item["days_late"] == 47


def test_my_stats_counts_only_my_loans(app):
    with app.app_context():
        db = get_db()
        _make_people(db)
        _loan(db, 1, borrower=2, returned=True)
        _loan(db, 1, borrower=2, returned=True)
        _loan(db, 1, borrower=3, returned=True)
        _loan(db, 1, borrower=3)
        _loan(db, 2, borrower=3, returned=True)  # not mine: ignored
        db.commit()
        stats = my_stats(db, 1)
    assert stats == {"lent_total": 4, "returned_total": 3, "most_reliable": "friend_a"}


def test_wall_page_shows_overdue_loan(client, auth, app):
    auth.register("fede")
    auth.logout()
    auth.register("giulia")
    client.post("/friends/1/add")
    with app.app_context():
        db = get_db()
        db.execute(
            "INSERT INTO loans (lender_id, borrower_id, category, title, quantity, due_date)"
            " VALUES (2, 1, 'object', 'Blue umbrella', 1, ?)",
            ((date.today() - timedelta(days=12)).isoformat(),),
        )
        db.commit()
    page = client.get("/wall").get_data(as_text=True)
    assert "Blue umbrella" in page
    assert "12 days" in page


def test_seed_fills_fedes_wall(app):
    from seed import seed_database
    with app.app_context():
        seed_database()
        db = get_db()
        titles = [loan["title"] for loan in wall_loans(db, 1, date.today())]
    assert titles[0] == "Black umbrella"      # 47 days: the worst offender
    assert "Camping tent" in titles           # marco -> sara, both fede's friends
    assert "Guitar" not in titles             # luca is not fede's friend
