# Prestami

**Who has your umbrella?** Prestami is a small web app to keep track of the things
you lend to your friends (objects and money) so nothing gets lost and nobody gets
upset. Lending something takes a few seconds: take a photo, pick a friend, choose a
date. The photo is cut out automatically and becomes a sticker. Loans that are late
end up on the **Wall of Shame**.

Project for the *Lab of Web Technologies* course, Ca' Foscari University of Venice,
academic year 2026-27.

---

## 1. Description and goals

Everybody has lent something that never came back. Group chats are not a good
place to remember who has what, and asking for things back is awkward. Prestami
turns lending into a simple, friendly routine:

- **Record a loan** in one form: an object (with photo and quantity) or money
  (with amount and reason), given to a friend or to someone without an account.
- **See both sides**: what you lent and what you borrowed, with a traffic light
  (on time / due soon / late) and plain words ("Due in 2 days", "47 days late").
- **Close a loan** with one tap when the thing comes back. Only the lender can do it.
- **Friends**: add anyone on Prestami with one tap. Friendship is instant and works
  both ways. Loans between you stay even if you remove a friend.
- **Wall of Shame**: the late loans between you and your friends, hung on a real
  wall like notes with tape, plus a few numbers about how reliable your friends are.

**Goals of the project.** Show, in a small but complete and polished app, the topics
of the course: semantic HTML, CSS (selectors, box model, layout, responsive design),
JavaScript (DOM, events, `fetch`), a Flask server that answers GET and POST requests,
an SQLite database, sessions and cookies for logging in, and basic web security.

---

## 2. How to run it

You need **Python 3.10 or newer**. Open a terminal in the `prestami` folder.

```bash
# 1. Create a virtual environment and install the required libraries
python3 -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt

# 2. (Optional) automatic background removal for photos
#    It downloads an AI model the first time it runs, so it needs internet once.
#    Without it the app works the same: photos are shown in a white frame.
#    Needs Python 3.11 or newer.
pip install -r requirements-optional.txt

# 3. Create the database with example data
flask --app app seed

# 4. Start the app
flask --app app run
```

Then open **http://127.0.0.1:5000** and log in.

| Demo user | Password |
|---|---|
| `fede` (has the most loans) | `password123` |
| `giulia`, `marco`, `sara`, `luca` | `password123` |

**Try it from your phone** (same Wi-Fi as the computer):
`flask --app app run --host 0.0.0.0`, then open `http://<your-computer-IP>:5000`
on the phone. The "Take a photo" button opens the camera directly.

Other commands:

```bash
flask --app app init-db   # empty database, no example data
pytest                    # run the automatic tests (69 tests)
```

In production, set a secret key for the session cookie:
`export PRESTAMI_SECRET="a-long-random-string"`.

---

## 3. Where the course topics are

| Topic | Where to look |
|---|---|
| Semantic HTML, forms with `label`/`for`/`id`, `fieldset`, `details` | `templates/` (e.g. `loans/new.html`, `loans/detail.html`) |
| Template inheritance and reusable pieces | `templates/base.html`, `_loan_row.html`, `_sticker.html` |
| CSS selectors (class, id, attribute, descendant, pseudo-classes) | `static/css/style.css` |
| Box model, positioning, flexbox, grid | `style.css` sections 4, 10, 15 |
| Responsive design (mobile first, media queries, safe areas) | `style.css` sections 4 and 15 |
| CSS variables (design tokens), animations, `prefers-reduced-motion` | `style.css` sections 2 and 18 |
| DOM manipulation and events | `static/js/segments.js`, `loan-form.js`, `friends.js` |
| Asynchronous requests with `fetch` and JSON | `friends.js`, `return-loan.js` ↔ routes in `app.py` |
| Client-side validation (mirrors the server) | `loan-form.js` → `checkForm()` |
| Flask routes, GET vs POST, templates, error pages (404, 413) | `app.py` |
| Sessions, cookies, login, `login_required` decorator | `app.py`, section 2 |
| SQLite: tables, keys, `CHECK` constraints, `JOIN`, `GROUP BY` | `schema.sql`, `loans.py` (`wall_loans`, `my_stats`) |
| File upload (`multipart/form-data`) and image processing | `images.py`, `new_loan()` in `app.py` |
| Testing | `tests/` (pytest + Flask test client) |

### Security

- Passwords are stored only as salted hashes (`werkzeug.security`).
- The session cookie is signed with the secret key, and marked `SameSite=Lax`:
  other websites cannot submit forms to Prestami in your name (CSRF).
- Every SQL query uses `?` placeholders, never string concatenation (no SQL injection).
- Jinja escapes everything it prints (no XSS from user text).
- Every action checks ownership: strangers get 404 on someone else's loan,
  only the lender can mark a loan as returned (403 otherwise).
- Uploads: size limit (8 MB), allowed extensions, the file must open as an image,
  saved under a random name.
- All form data is validated again on the server, even if the browser already checked it
  (including limits: at most 999 items, at most €1,000,000).

---

## 4. Project structure

```
prestami/
├── app.py            all routes, in sections: setup, accounts, loans, friends, wall, errors
├── db.py             SQLite connection and the init-db command
├── loans.py          loan rules: status, money parsing, form validation, Wall queries
├── images.py         photo upload, resize, optional background removal
├── seed.py           example data (flask --app app seed)
├── schema.sql        database tables
├── templates/        HTML pages (Jinja)
├── static/
│   ├── css/style.css one style sheet, divided in numbered sections
│   ├── js/           one small script per page feature
│   ├── fonts/        local web fonts
│   ├── icons/        SVG icon sprite
│   ├── textures/     real paper, cardboard, wall and wood textures
│   └── uploads/      photos of the loans (seed_* are the example ones)
└── tests/            automatic tests
```

---

## 5. Team and roles

The code was written **together, in person**, on one computer, discussing every
part. Each member was **responsible** for one area of competence: they took the
decisions in that area and can explain it in detail.

| Member | Area | Responsibilities |
|---|---|---|
| *Name Surname* | **Data and database** | Database design (`schema.sql`): tables, relations, constraints; SQL queries (`loans.py`); example data (`seed.py`) |
| *Name Surname* | **Interface and user experience** | Pages and texts (`templates/`), visual design and style sheet (`style.css`), accessibility and responsive layout, textures and fonts |
| *Name Surname* | **Server and logic** | Flask routes, sessions and login (`app.py`), JavaScript interactivity (`static/js/`), photo upload and background removal (`images.py`), security, tests |
| Everyone | **Shared** | Project idea, proposal, manual testing, this README, final presentation |

---

## 6. Limits and future improvements

- **No notifications**: a friend is not warned when a loan is about to expire.
  A daily email or a push notification would be the next step.
- **Only the lender records loans**: a borrower cannot add something they
  received from a person without an account.
- **No password recovery**, since we decided not to ask for an email.
- **No edit/delete of a loan** after it is created (only "returned").
- Background removal runs on the server and takes 1–2 seconds per photo; with many
  users it should move to a background job.
- The app runs locally with Flask's development server; a real deployment would use
  a production server (e.g. Gunicorn) and HTTPS.

---

## 7. Credits and licenses

- Textures: ambientCG and Poly Haven (CC0). Fonts: Fraunces, Nunito (OFL) and
  Permanent Marker (Apache 2.0). Icons: Lucide (ISC). Details in
  `static/textures/LICENSES.md`.
- Example photos: Wikimedia Commons, see `static/uploads/SEED_LICENSES.md`.
- Background removal: [rembg](https://github.com/danielgatis/rembg) (MIT).
