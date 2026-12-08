"""
Loan helpers: small functions about loans that do not need Flask.

Keeping them here (and not inside the routes) makes them easy to read
and easy to test on their own.
"""

import re
from datetime import date

# How many days before the deadline a loan turns "due soon".
DUE_SOON_DAYS = 3


def days_until(due_date, today):
    """Days from today to the due date (negative if the date has passed)."""
    return (date.fromisoformat(due_date) - today).days


def loan_status(due_date, today):
    """Traffic light of a loan: 'ok', 'due_soon' or 'overdue'.

    The status is calculated every time, never stored in the database,
    so it is always correct whatever day it is.
    """
    if due_date is None:
        return "ok"
    days_left = days_until(due_date, today)
    if days_left < 0:
        return "overdue"
    if days_left <= DUE_SOON_DAYS:
        return "due_soon"
    return "ok"


def status_label(due_date, today):
    """Human sentence for the status, e.g. 'Due in 2 days' or '47 days late'."""
    if due_date is None:
        return "No due date"
    days_left = days_until(due_date, today)
    if days_left > 1:
        return f"Due in {days_left} days"
    if days_left == 1:
        return "Due tomorrow"
    if days_left == 0:
        return "Due today"
    days_late = -days_left
    return "1 day late" if days_late == 1 else f"{days_late} days late"


MAX_QUANTITY = 999
MAX_AMOUNT_CENTS = 100_000_000   # €1,000,000: more than enough between friends


def parse_amount(text):
    """Turn what the user typed ('12,50', '€ 7.05', '12') into cents.

    Returns None when the text is not a positive amount of money
    (or is unrealistically large).
    """
    # Keep digits, commas and dots; "12,50" (Italian style) becomes "12.50".
    cleaned = text.replace("€", "").strip().replace(",", ".")
    if not re.fullmatch(r"[0-9]+(\.[0-9]{1,2})?", cleaned):
        return None
    cents = round(float(cleaned) * 100)
    return cents if 0 < cents <= MAX_AMOUNT_CENTS else None


def format_money(cents):
    """1250 -> '€12.50'"""
    return f"€{cents // 100}.{cents % 100:02d}"


def validate_loan_form(form, friend_ids, today):
    """Check the "new loan" form.

    form       -- the submitted fields (request.form)
    friend_ids -- ids of the current user's friends
    today      -- today's date

    Returns (values, errors): the clean values ready for the database, and a
    dict {field: message}. The loan can be saved only if errors is empty.
    """
    errors = {}
    values = {
        "category": form.get("category", "object"),
        "title": "",
        "quantity": None,
        "amount_cents": None,
        "borrower_id": None,
        "borrower_name": None,
        "due_date": form.get("due_date", "").strip() or None,
        "note": form.get("note", "").strip() or None,
    }

    # What: an object (name + quantity) or money (amount + optional reason).
    if values["category"] == "object":
        values["title"] = form.get("title", "").strip()
        if not values["title"]:
            errors["title"] = "What did you lend?"
        elif len(values["title"]) > 60:
            errors["title"] = "Keep it under 60 characters."

        # re.fullmatch with [0-9] accepts only plain digits ("²" is a digit
        # for str.isdigit(), but int() cannot read it).
        quantity = form.get("quantity", "1").strip() or "1"
        if not re.fullmatch(r"[0-9]+", quantity) or int(quantity) < 1:
            errors["quantity"] = "The quantity must be at least 1."
        elif int(quantity) > MAX_QUANTITY:
            errors["quantity"] = f"The quantity can be at most {MAX_QUANTITY}."
        else:
            values["quantity"] = int(quantity)

    elif values["category"] == "money":
        values["amount_cents"] = parse_amount(form.get("amount", ""))
        if values["amount_cents"] is None:
            errors["amount"] = "Write a valid amount, like 12.50"
        values["title"] = form.get("reason", "").strip()[:60] or "Money"

    else:
        errors["category"] = "Choose object or money."

    # Who: one of my friends, or just a name for people without an account.
    if form.get("borrower_type") == "name":
        values["borrower_name"] = form.get("borrower_name", "").strip()[:40]
        if not values["borrower_name"]:
            errors["borrower"] = "Who has it?"
    else:
        friend_id = form.get("friend_id", "")
        if not re.fullmatch(r"[0-9]+", friend_id):
            errors["borrower"] = "Who has it?"
        elif int(friend_id) not in friend_ids:
            errors["borrower"] = "That person is not one of your friends."
        else:
            values["borrower_id"] = int(friend_id)

    # When: optional, but it cannot be in the past.
    if values["due_date"]:
        try:
            if date.fromisoformat(values["due_date"]) < today:
                errors["due_date"] = "The due date cannot be in the past."
        except ValueError:
            errors["due_date"] = "Pick a date from the calendar."

    if values["note"] and len(values["note"]) > 200:
        errors["note"] = "Keep the note under 200 characters."

    return values, errors


# Order used to sort open loans: late ones first.
STATUS_ORDER = {"overdue": 0, "due_soon": 1, "ok": 2}


def describe_loan(row, today, me_id):
    """Turn a database row into a dict with everything the templates need.

    Adds: status, status_label, the other person's name, whether I am the
    lender, and the money amount as text.
    """
    loan = dict(row)
    loan["i_lent"] = loan["lender_id"] == me_id
    loan["i_borrowed"] = loan["borrower_id"] == me_id
    loan["status"] = loan_status(loan["due_date"], today)
    loan["status_label"] = status_label(loan["due_date"], today)
    if loan["i_lent"]:
        loan["other_person"] = loan.get("borrower_username") or loan["borrower_name"]
    else:
        loan["other_person"] = loan.get("lender_username")
    if loan["category"] == "money":
        loan["amount_text"] = format_money(loan["amount_cents"])
    return loan


def sort_open_loans(loans):
    """Late loans first, then the closest deadline; no deadline at the end."""
    return sorted(loans, key=lambda loan: (
        STATUS_ORDER[loan["status"]],
        loan["due_date"] or "9999-12-31",
    ))


# ---------------------------------------------------------------------------
# Wall of Shame
# ---------------------------------------------------------------------------

def wall_loans(db, user_id, today):
    """Overdue loans for the Wall of Shame, the latest ones first.

    A loan is on my wall if it is still open, past its due date, and
      - I am the lender or the borrower, or
      - the lender and the borrower are BOTH my friends.
    A friend's loan to a stranger stays private.
    """
    rows = db.execute(
        "SELECT loans.*,"
        " lender.username AS lender_username,"
        " borrower.username AS borrower_username"
        " FROM loans"
        " JOIN users AS lender ON lender.id = loans.lender_id"
        " LEFT JOIN users AS borrower ON borrower.id = loans.borrower_id"
        " WHERE loans.returned_at IS NULL"
        "   AND loans.due_date < ?"
        "   AND (loans.lender_id = ? OR loans.borrower_id = ?"
        "        OR (loans.lender_id IN (SELECT friend_id FROM friendships WHERE user_id = ?)"
        "            AND loans.borrower_id IN (SELECT friend_id FROM friendships WHERE user_id = ?)))",
        (today.isoformat(), user_id, user_id, user_id, user_id),
    ).fetchall()

    items = []
    for row in rows:
        item = dict(row)
        item["lender_name"] = row["lender_username"]
        item["borrower_display"] = row["borrower_username"] or row["borrower_name"]
        item["days_late"] = -days_until(row["due_date"], today)
        # A small rotation (-4..4 degrees) so the notes look hung by hand.
        # It comes from the id, so each note keeps its angle on every visit.
        item["tilt"] = (row["id"] * 7) % 9 - 4
        if row["category"] == "money":
            item["amount_text"] = format_money(row["amount_cents"])
        items.append(item)

    return sorted(items, key=lambda item: item["days_late"], reverse=True)


def my_stats(db, user_id):
    """Three numbers about the loans I made, shown on top of the wall."""
    totals = db.execute(
        "SELECT COUNT(*) AS lent_total, COUNT(returned_at) AS returned_total"
        " FROM loans WHERE lender_id = ?",
        (user_id,),
    ).fetchone()

    # The friend who gave back the most things to me.
    best = db.execute(
        "SELECT users.username, COUNT(*) AS returned"
        " FROM loans JOIN users ON users.id = loans.borrower_id"
        " WHERE loans.lender_id = ? AND loans.returned_at IS NOT NULL"
        " GROUP BY loans.borrower_id"
        " ORDER BY returned DESC, users.username"
        " LIMIT 1",
        (user_id,),
    ).fetchone()

    return {
        "lent_total": totals["lent_total"],
        "returned_total": totals["returned_total"],
        "most_reliable": best["username"] if best else None,
    }
