-- Prestami database schema.
-- Running this file deletes the old tables and creates them again from zero.

DROP TABLE IF EXISTS loans;
DROP TABLE IF EXISTS friendships;
DROP TABLE IF EXISTS users;

-- People who have an account.
-- COLLATE NOCASE makes "Marco" and "marco" the same username.
CREATE TABLE users (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    username      TEXT    NOT NULL UNIQUE COLLATE NOCASE,
    password_hash TEXT    NOT NULL,
    created_at    TEXT    NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- A friendship is stored twice (A -> B and B -> A),
-- so "who are my friends?" is always a simple query.
CREATE TABLE friendships (
    user_id    INTEGER NOT NULL REFERENCES users (id) ON DELETE CASCADE,
    friend_id  INTEGER NOT NULL REFERENCES users (id) ON DELETE CASCADE,
    created_at TEXT    NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (user_id, friend_id),
    CHECK (user_id <> friend_id)
);

-- Something lent by one user to someone else.
CREATE TABLE loans (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    lender_id     INTEGER NOT NULL REFERENCES users (id) ON DELETE CASCADE,

    -- The borrower is either a registered user OR just a name.
    borrower_id   INTEGER REFERENCES users (id) ON DELETE SET NULL,
    borrower_name TEXT,

    category      TEXT    NOT NULL,       -- 'object' or 'money'
    title         TEXT    NOT NULL,       -- "Umbrella", or the reason for money
    quantity      INTEGER,                -- only for objects
    amount_cents  INTEGER,                -- only for money, in cents (12.50 EUR = 1250)

    photo         TEXT,                   -- file name in static/uploads, or NULL
    photo_cut_out INTEGER NOT NULL DEFAULT 0,  -- 1 if the background was removed
    note          TEXT,

    due_date      TEXT,                   -- 'YYYY-MM-DD', NULL means no deadline
    created_at    TEXT    NOT NULL DEFAULT CURRENT_TIMESTAMP,
    returned_at   TEXT,                   -- NULL while the loan is still open

    CHECK (category IN ('object', 'money')),
    CHECK ((borrower_id IS NULL) <> (borrower_name IS NULL)),
    CHECK (quantity IS NULL OR quantity >= 1),
    CHECK (amount_cents IS NULL OR amount_cents > 0),
    CHECK (category <> 'object' OR quantity IS NOT NULL),
    CHECK (category <> 'money' OR amount_cents IS NOT NULL)
);
