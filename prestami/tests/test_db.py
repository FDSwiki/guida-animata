"""Tests for the database schema (tables and safety rules)."""

import sqlite3

import pytest

from db import get_db


def test_init_db_creates_tables(app):
    with app.app_context():
        rows = get_db().execute(
            "SELECT name FROM sqlite_master WHERE type = 'table'"
        ).fetchall()
        names = {row["name"] for row in rows}
    assert {"users", "friendships", "loans"} <= names


def _add_user(db, username):
    """Insert a user directly and return the new id."""
    cursor = db.execute(
        "INSERT INTO users (username, password_hash) VALUES (?, ?)",
        (username, "hash"),
    )
    return cursor.lastrowid


def test_loan_check_constraints(app):
    with app.app_context():
        db = get_db()
        lender = _add_user(db, "fede")
        friend = _add_user(db, "giulia")

        # A loan cannot point to a registered friend AND a free-text name.
        with pytest.raises(sqlite3.IntegrityError):
            db.execute(
                "INSERT INTO loans (lender_id, borrower_id, borrower_name,"
                " category, title, quantity) VALUES (?, ?, ?, 'object', 'Book', 1)",
                (lender, friend, "Grandma"),
            )

        # Only the two known categories are allowed.
        with pytest.raises(sqlite3.IntegrityError):
            db.execute(
                "INSERT INTO loans (lender_id, borrower_id, category, title, quantity)"
                " VALUES (?, ?, 'book', 'Book', 1)",
                (lender, friend),
            )
