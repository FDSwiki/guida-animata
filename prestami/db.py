"""
Database helpers.

Flask opens one SQLite connection per request and closes it at the end.
All queries in the project are plain SQL with "?" placeholders, so user
input is never glued into the SQL text (this prevents SQL injection).
"""

import sqlite3

import click
from flask import current_app, g


def get_db():
    """Return the connection for the current request, opening it if needed."""
    if "db" not in g:
        g.db = sqlite3.connect(current_app.config["DATABASE"])
        # Rows behave like dictionaries: row["username"] instead of row[1].
        g.db.row_factory = sqlite3.Row
        # SQLite ignores foreign keys unless we switch them on.
        g.db.execute("PRAGMA foreign_keys = ON")
    return g.db


def close_db(error=None):
    """Close the connection at the end of the request (if one was opened)."""
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_db():
    """Create all tables from schema.sql (existing data is deleted)."""
    db = get_db()
    with current_app.open_resource("schema.sql") as file:
        db.executescript(file.read().decode("utf-8"))


@click.command("init-db")
def init_db_command():
    """Terminal command: flask --app app init-db"""
    init_db()
    click.echo("Database created.")


def register_db(app):
    """Connect the helpers above to the Flask app."""
    app.teardown_appcontext(close_db)
    app.cli.add_command(init_db_command)
