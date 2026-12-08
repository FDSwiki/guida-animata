"""
Example data, so the app looks alive the first time you open it.

    flask --app app seed

It recreates the database and adds five users (password: password123),
their friendships and a dozen loans. Every date is calculated from today,
so the overdue loans are overdue whatever day you run it.

The example photos are already cut out and live in static/uploads/seed_*.webp
(sources and licenses: static/uploads/SEED_LICENSES.md).
"""

import os
from datetime import date, datetime, timedelta

import click
from flask import current_app
from werkzeug.security import generate_password_hash

from db import get_db, init_db

DEMO_PASSWORD = "password123"
USERS = ["fede", "giulia", "marco", "sara", "luca"]

# Who is friends with whom (each pair becomes two rows).
FRIENDS = [
    ("fede", "giulia"), ("fede", "marco"), ("fede", "sara"),
    ("giulia", "marco"), ("marco", "sara"), ("giulia", "luca"),
]

# lender, borrower (user or plain name), what, photo, lent N days ago,
# due in N days (negative = already late, None = no deadline), returned?
LOANS = [
    ("fede", "marco", {"title": "Black umbrella"}, "umbrella", 60, -47, False),
    ("fede", "giulia", {"title": "Camera"}, "camera", 10, 2, False),
    ("fede", "Grandma", {"amount_cents": 2000, "title": "Bingo night"}, None, 20, -5, False),
    ("giulia", "fede", {"title": "Orange sweater"}, "sweater", 15, 10, False),
    ("marco", "fede", {"title": "Headphones"}, "headphones", 30, -12, False),
    ("sara", "marco", {"title": "Cordless drill"}, "drill", 40, -21, False),
    ("giulia", "marco", {"amount_cents": 1500, "title": "Pizza on Friday"}, None, 25, -9, False),
    ("fede", "sara", {"title": "Cast iron pan"}, "skillet", 5, 20, False),
    ("luca", "giulia", {"title": "Guitar"}, "guitar", 50, -30, False),
    ("fede", "giulia", {"title": "Hoodie"}, "hoodie", 40, -20, True),
    ("marco", "sara", {"title": "Camping tent"}, "tent", 70, -35, False),
    ("fede", "marco", {"amount_cents": 500, "title": "Coffee"}, None, 3, None, False),
    ("fede", "sara", {"title": "Web Technologies notes"}, None, 30, -2, False),
]


def seed_database():
    """Recreate the database and fill it with the example data."""
    init_db()
    db = get_db()
    today = date.today()

    ids = {}
    password_hash = generate_password_hash(DEMO_PASSWORD)
    for days_ago, username in enumerate(USERS):
        cursor = db.execute(
            "INSERT INTO users (username, password_hash, created_at) VALUES (?, ?, ?)",
            (username, password_hash, _timestamp(today, 90 - days_ago)),
        )
        ids[username] = cursor.lastrowid

    for a, b in FRIENDS:
        db.execute("INSERT INTO friendships (user_id, friend_id) VALUES (?, ?), (?, ?)",
                   (ids[a], ids[b], ids[b], ids[a]))

    for lender, borrower, what, photo, lent_days_ago, due_in, returned in LOANS:
        is_money = "amount_cents" in what
        photo_file = _seed_photo(photo)
        db.execute(
            "INSERT INTO loans (lender_id, borrower_id, borrower_name, category, title,"
            " quantity, amount_cents, photo, photo_cut_out, due_date, created_at, returned_at)"
            " VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (
                ids[lender],
                ids.get(borrower),                         # registered user...
                None if borrower in ids else borrower,     # ...or just a name
                "money" if is_money else "object",
                what["title"],
                None if is_money else 1,
                what.get("amount_cents"),
                photo_file,
                1 if photo_file else 0,
                None if due_in is None else (today + timedelta(days=due_in)).isoformat(),
                _timestamp(today, lent_days_ago),
                _timestamp(today, 2) if returned else None,
            ),
        )
    db.commit()


def _timestamp(today, days_ago):
    """'YYYY-MM-DD HH:MM:SS' for N days ago, at a friendly afternoon hour."""
    moment = datetime.combine(today - timedelta(days=days_ago), datetime.min.time())
    return (moment + timedelta(hours=17, minutes=30)).isoformat(sep=" ")


def _seed_photo(name):
    """File name of an example photo, or None if it is missing."""
    if name is None:
        return None
    filename = f"seed_{name}.webp"
    path = os.path.join(current_app.config["UPLOAD_FOLDER"], filename)
    return filename if os.path.exists(path) else None


@click.command("seed")
def seed_command():
    """Terminal command: flask --app app seed"""
    seed_database()
    click.echo(f"Example data ready. Log in as 'fede' with password '{DEMO_PASSWORD}'.")
