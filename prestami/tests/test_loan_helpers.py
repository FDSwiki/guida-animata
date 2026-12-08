"""Tests for the small helper functions in loans.py (no database needed)."""

from datetime import date

import pytest

from loans import loan_status, parse_amount, status_label

TODAY = date(2027, 1, 10)


@pytest.mark.parametrize(("due_date", "expected"), [
    (None, "ok"),             # no deadline: never late
    ("2027-01-20", "ok"),     # 10 days left
    ("2027-01-13", "due_soon"),  # exactly 3 days left
    ("2027-01-10", "due_soon"),  # due today
    ("2027-01-09", "overdue"),   # yesterday
])
def test_loan_status(due_date, expected):
    assert loan_status(due_date, TODAY) == expected


@pytest.mark.parametrize(("text", "cents"), [
    ("12", 1200),
    ("12,50", 1250),
    ("12.5", 1250),
    ("€ 7,05", 705),
    ("abc", None),
    ("-3", None),
    ("0", None),
    ("", None),
])
def test_parse_amount(text, cents):
    assert parse_amount(text) == cents


@pytest.mark.parametrize(("due_date", "label"), [
    (None, "No due date"),
    ("2027-01-12", "Due in 2 days"),
    ("2027-01-11", "Due tomorrow"),
    ("2027-01-10", "Due today"),
    ("2027-01-09", "1 day late"),
    ("2026-11-24", "47 days late"),
])
def test_status_label(due_date, label):
    assert status_label(due_date, TODAY) == label
