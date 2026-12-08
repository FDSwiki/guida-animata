"""
Prestami - keep track of the things you lend to your friends.

This file creates the Flask app and contains every route (URL) of the site.
The routes are grouped in sections, one for each area of the app:

    1. Setup
    2. Accounts   (register, login, logout, profile)
    3. Loans      (list, new loan, detail, mark as returned)
    4. Friends    (list of people, add / remove friend)
    5. Wall       (the Wall of Shame)
    6. Errors     (custom 404 page)

Run it with:  flask --app app run
"""

import functools
import os
import re
from datetime import date, datetime

from flask import (Flask, abort, g, jsonify, redirect, render_template,
                   request, session, url_for)
from werkzeug.security import check_password_hash, generate_password_hash

from db import get_db, register_db
from images import PhotoError, save_photo
from seed import seed_command
from loans import (describe_loan, my_stats, sort_open_loans, validate_loan_form,
                   wall_loans)


# ---------------------------------------------------------------------------
# 1. Setup
# ---------------------------------------------------------------------------

app = Flask(__name__, instance_relative_config=True)

app.config.from_mapping(
    # The secret key signs the session cookie. In production it must
    # come from an environment variable; the default is for development.
    SECRET_KEY=os.environ.get("PRESTAMI_SECRET", "dev-only-change-me"),
    DATABASE=os.path.join(app.instance_path, "prestami.sqlite"),
    UPLOAD_FOLDER=os.path.join(app.root_path, "static", "uploads"),
    # Refuse uploads bigger than 8 MB (Flask answers with error 413).
    MAX_CONTENT_LENGTH=8 * 1024 * 1024,
    # "Lax": the browser does not send our cookie when another website
    # submits a form to Prestami, so nobody can act on your behalf (CSRF).
    SESSION_COOKIE_SAMESITE="Lax",
)

# The instance folder holds the database file.
os.makedirs(app.instance_path, exist_ok=True)

register_db(app)
app.cli.add_command(seed_command)


def create_app(test_config=None):
    """Return the app, optionally with test settings (used by the tests)."""
    if test_config:
        app.config.update(test_config)
    return app


# ---------------------------------------------------------------------------
# 2. Accounts
# ---------------------------------------------------------------------------

USERNAME_PATTERN = re.compile(r"^[A-Za-z0-9_]+$")


@app.before_request
def load_logged_in_user():
    """Before every request, look up who is logged in (if anyone)."""
    user_id = session.get("user_id")
    if user_id is None:
        g.user = None
    else:
        g.user = get_db().execute(
            "SELECT * FROM users WHERE id = ?", (user_id,)
        ).fetchone()


def login_required(view):
    """Decorator: send anonymous visitors to the login page.

    Our JavaScript (fetch) asks for JSON: it gets a clear 401 error
    instead of the login page, so it never thinks a request worked.
    """
    @functools.wraps(view)
    def wrapped_view(*args, **kwargs):
        if g.user is None:
            if request.accept_mimetypes.best == "application/json":
                return jsonify(ok=False, error="Please log in again."), 401
            return redirect(url_for("login"))
        return view(*args, **kwargs)
    return wrapped_view


def validate_registration(username, password, confirm):
    """Check the registration form. Returns a dict {field: error message}."""
    errors = {}
    if not 3 <= len(username) <= 20:
        errors["username"] = "Usernames are 3 to 20 characters long."
    elif not USERNAME_PATTERN.match(username):
        errors["username"] = "Use only letters, numbers and underscores."
    if len(password) < 8:
        errors["password"] = "Use at least 8 characters."
    elif password != confirm:
        errors["confirm"] = "The two passwords do not match."
    return errors


@app.route("/")
def index():
    """Home: your loans if you are logged in, otherwise the login page."""
    if g.user:
        return redirect(url_for("loans_list"))
    return redirect(url_for("login"))


@app.route("/register", methods=["GET", "POST"])
def register():
    """Show the sign-up form (GET) or create the account (POST)."""
    errors = {}
    username = ""

    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        confirm = request.form.get("confirm", "")
        errors = validate_registration(username, password, confirm)

        if not errors:
            db = get_db()
            existing = db.execute(
                "SELECT id FROM users WHERE username = ?", (username,)
            ).fetchone()
            if existing:
                errors["username"] = "This username is already taken."

        if not errors:
            # We never store the password itself, only a salted hash.
            cursor = db.execute(
                "INSERT INTO users (username, password_hash) VALUES (?, ?)",
                (username, generate_password_hash(password)),
            )
            db.commit()
            session.clear()
            session["user_id"] = cursor.lastrowid
            return redirect(url_for("loans_list"))

    return render_template("auth/register.html", errors=errors, username=username)


@app.route("/login", methods=["GET", "POST"])
def login():
    """Show the login form (GET) or check the credentials (POST)."""
    error = None
    username = ""

    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        user = get_db().execute(
            "SELECT * FROM users WHERE username = ?", (username,)
        ).fetchone()

        # Same message for both cases, so nobody can guess which usernames exist.
        if user is None or not check_password_hash(user["password_hash"], password):
            error = "Wrong username or password."
        else:
            session.clear()
            session["user_id"] = user["id"]
            return redirect(url_for("loans_list"))

    return render_template("auth/login.html", error=error, username=username)


@app.route("/logout", methods=["POST"])
def logout():
    """Forget the logged-in user. POST only, so a link cannot log you out."""
    session.clear()
    return redirect(url_for("login"))


@app.route("/profile")
@login_required
def profile():
    """Your account page."""
    return render_template("profile.html")


# ---------------------------------------------------------------------------
# 3. Loans
# ---------------------------------------------------------------------------

# Every loan query starts like this: the loan plus the names of both people.
LOAN_QUERY = (
    "SELECT loans.*,"
    " lender.username AS lender_username,"
    " borrower.username AS borrower_username"
    " FROM loans"
    " JOIN users AS lender ON lender.id = loans.lender_id"
    " LEFT JOIN users AS borrower ON borrower.id = loans.borrower_id"
)


@app.route("/loans")
@login_required
def loans_list():
    """Your loans: what you lent and what you borrowed, plus the history."""
    me = g.user["id"]
    today = date.today()
    rows = get_db().execute(
        LOAN_QUERY + " WHERE loans.lender_id = ? OR loans.borrower_id = ?"
        " ORDER BY loans.created_at DESC",
        (me, me),
    ).fetchall()
    loans = [describe_loan(row, today, me) for row in rows]

    open_loans = [loan for loan in loans if loan["returned_at"] is None]
    return render_template(
        "loans/list.html",
        active_tab="loans",
        lent=sort_open_loans([loan for loan in open_loans if loan["i_lent"]]),
        borrowed=sort_open_loans([loan for loan in open_loans if not loan["i_lent"]]),
        history=[loan for loan in loans if loan["returned_at"] is not None],
    )


@app.route("/loans/new", methods=["GET", "POST"])
@login_required
def new_loan():
    """Show the "new loan" form (GET) or save the loan (POST)."""
    friends = get_friends(g.user["id"])
    values, errors = {}, {}

    if request.method == "POST":
        friend_ids = [friend["id"] for friend in friends]
        values, errors = validate_loan_form(request.form, friend_ids, date.today())

        # The photo is optional and only for objects.
        photo, cut_out = None, False
        upload = request.files.get("photo")
        if not errors and values["category"] == "object" and upload and upload.filename:
            try:
                photo, cut_out = save_photo(upload, app.config["UPLOAD_FOLDER"])
            except PhotoError as problem:
                errors["photo"] = str(problem)

        if not errors:
            db = get_db()
            db.execute(
                "INSERT INTO loans (lender_id, borrower_id, borrower_name, category,"
                " title, quantity, amount_cents, photo, photo_cut_out, note, due_date)"
                " VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (g.user["id"], values["borrower_id"], values["borrower_name"],
                 values["category"], values["title"], values["quantity"],
                 values["amount_cents"], photo, int(cut_out), values["note"],
                 values["due_date"]),
            )
            db.commit()
            return redirect(url_for("loans_list"))

        # Keep what the user typed, so they only fix the wrong field.
        values = request.form

    return render_template("loans/new.html", friends=friends, values=values,
                           errors=errors, today=date.today().isoformat())


def get_visible_loan(loan_id):
    """Return a loan I am allowed to see, otherwise 404.

    I can see a loan if I am the lender or the borrower, or if they are
    BOTH my friends (the same rule as the Wall of Shame).
    Everyone else gets "not found" (not "forbidden"), so they cannot even
    learn that the loan exists.
    """
    row = get_db().execute(LOAN_QUERY + " WHERE loans.id = ?", (loan_id,)).fetchone()
    me = g.user["id"]
    if row is None:
        abort(404)
    is_mine = me in (row["lender_id"], row["borrower_id"])
    friend_ids = {friend["id"] for friend in get_friends(me)}
    between_friends = row["lender_id"] in friend_ids and row["borrower_id"] in friend_ids
    if not (is_mine or between_friends):
        abort(404)
    return describe_loan(row, date.today(), me)


@app.route("/loans/<int:loan_id>")
@login_required
def loan_detail(loan_id):
    """One loan, with the big photo and the "returned" button."""
    loan = get_visible_loan(loan_id)
    # Opened from the Wall of Shame? Then "back" goes to the wall.
    from_wall = request.args.get("back") == "wall"
    return render_template("loans/detail.html", loan=loan, from_wall=from_wall,
                           active_tab="wall" if from_wall else "loans")


@app.route("/loans/<int:loan_id>/return", methods=["POST"])
@login_required
def return_loan(loan_id):
    """Mark a loan as returned. Only the lender can do it.

    Called by return-loan.js with fetch(), so it answers with JSON.
    Pressing it twice is harmless: the first date is kept.
    """
    loan = get_visible_loan(loan_id)
    if not loan["i_lent"]:
        return jsonify(ok=False, error="Only the lender can do this."), 403

    if loan["returned_at"] is None:
        db = get_db()
        returned_at = datetime.now().isoformat(timespec="seconds")
        db.execute("UPDATE loans SET returned_at = ? WHERE id = ?", (returned_at, loan_id))
        db.commit()
    else:
        returned_at = loan["returned_at"]

    return jsonify(ok=True, returned_at=returned_at)


# ---------------------------------------------------------------------------
# 4. Friends
# ---------------------------------------------------------------------------

def get_friends(user_id):
    """Return the friends of a user (id and username), sorted by name."""
    return get_db().execute(
        "SELECT users.id, users.username"
        " FROM friendships JOIN users ON users.id = friendships.friend_id"
        " WHERE friendships.user_id = ?"
        " ORDER BY users.username",
        (user_id,),
    ).fetchall()


@app.route("/friends")
@login_required
def friends_list():
    """Everybody on Prestami, with your friends first."""
    friends = get_friends(g.user["id"])
    friend_ids = [friend["id"] for friend in friends]

    others = [
        person for person in get_db().execute(
            "SELECT id, username FROM users WHERE id <> ? ORDER BY username",
            (g.user["id"],),
        ).fetchall()
        if person["id"] not in friend_ids
    ]
    return render_template("friends.html", active_tab="friends",
                           friends=friends, others=others)


@app.route("/friends/<int:user_id>/add", methods=["POST"])
@login_required
def add_friend(user_id):
    """Become friends with someone, instantly and in both directions.

    Called by friends.js with fetch(), so it answers with JSON.
    """
    if user_id == g.user["id"]:
        return jsonify(ok=False, error="You are already your own best friend."), 400

    db = get_db()
    if db.execute("SELECT id FROM users WHERE id = ?", (user_id,)).fetchone() is None:
        abort(404)

    # Two rows: me -> them and them -> me. OR IGNORE skips existing rows.
    db.execute("INSERT OR IGNORE INTO friendships (user_id, friend_id) VALUES (?, ?)",
               (g.user["id"], user_id))
    db.execute("INSERT OR IGNORE INTO friendships (user_id, friend_id) VALUES (?, ?)",
               (user_id, g.user["id"]))
    db.commit()
    return jsonify(ok=True, is_friend=True)


@app.route("/friends/<int:user_id>/remove", methods=["POST"])
@login_required
def remove_friend(user_id):
    """Stop being friends (both directions). Loans between you stay."""
    db = get_db()
    db.execute(
        "DELETE FROM friendships"
        " WHERE (user_id = ? AND friend_id = ?) OR (user_id = ? AND friend_id = ?)",
        (g.user["id"], user_id, user_id, g.user["id"]),
    )
    db.commit()
    return jsonify(ok=True, is_friend=False)


# ---------------------------------------------------------------------------
# 5. Wall
# ---------------------------------------------------------------------------

@app.route("/wall")
@login_required
def wall():
    """The Wall of Shame: overdue loans between you and your friends."""
    db = get_db()
    return render_template(
        "wall.html",
        active_tab="wall",
        items=wall_loans(db, g.user["id"], date.today()),
        stats=my_stats(db, g.user["id"]),
    )


# ---------------------------------------------------------------------------
# 6. Errors
# ---------------------------------------------------------------------------

@app.errorhandler(404)
def page_not_found(error):
    """Show our own friendly page instead of the default 404."""
    return render_template("404.html"), 404


@app.errorhandler(413)
def photo_too_large(error):
    """The upload was bigger than MAX_CONTENT_LENGTH: show the form again."""
    if g.get("user") is None:
        return redirect(url_for("login"))
    return render_template(
        "loans/new.html",
        friends=get_friends(g.user["id"]),
        values={},
        errors={"photo": "This photo is too large (max 8 MB)."},
        today=date.today().isoformat(),
    ), 413
