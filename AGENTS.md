# Instructions for AI agents

This repository is an interactive study guide for **Prestami**, a Flask + SQLite + HTML/CSS/JS loan
tracker built for the "Lab of Web Technologies" exam at Ca' Foscari. The person you are helping is
one of the three students who built it and is preparing for the oral exam. Talk to them in
**Italian**; the oral exam itself is in **English**.

Your two jobs: (1) install and start the guide, (2) act as a tutor when they ask about the code.

## 1. Install and start

Requirements: Python 3.10 or newer. Nothing else: no Node, no database server, no internet access
after `pip install`.

Run every command from the repository root (the folder that contains `guida.py`).

### macOS / Linux

```bash
python3 --version                    # must print 3.10 or higher
python3 -m venv .venv
.venv/bin/python -m pip install --upgrade pip
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python guida.py --check    # expect: "OK: 9 chapters, ... steps, ... questions, ... course topics."
.venv/bin/python -m pytest -q        # expect: all tests passed
.venv/bin/python guida.py            # starts the server and opens the browser
```

### Windows (PowerShell or cmd)

```powershell
py --version                         # must print 3.10 or higher (or: python --version)
py -m venv .venv
.venv\Scripts\python -m pip install --upgrade pip
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python guida.py --check
.venv\Scripts\python -m pytest -q
.venv\Scripts\python guida.py
```

Calling the venv's Python directly (`.venv/bin/python`, `.venv\Scripts\python`) avoids activation
problems, including PowerShell's execution policy.

### After starting

- The guide is at **http://127.0.0.1:5055/guida/**. The real app is at http://127.0.0.1:5055/.
- `guida.py` keeps running in the foreground; it is a server. If your tool blocks on foreground
  processes, start it in the background (and use `--no-browser`, then tell the user the URL).
- The first start creates the demo database automatically. Demo users: `fede`, `giulia`, `marco`,
  `sara`, `luca`; password `password123`.
- Tell the user, in Italian: the URL, the four modes (keys 1-4: Percorso, Dal vivo, Mappa,
  Interrogazione), the "Area" filter for their own part of the project, and the "Ripristina dati"
  button.

### Options

| Command | Effect |
|---|---|
| `python guida.py --port 5056` | use another port (if 5055 is taken) |
| `python guida.py --host 0.0.0.0` | reachable from other devices on the network (only if asked) |
| `python guida.py --reset` | recreate the demo data, then start |
| `python guida.py --no-browser` | do not open a browser window |
| `python guida.py --check` | only validate that every chapter points to real code; exit 1 if not |

### Troubleshooting

| Symptom | Fix |
|---|---|
| `Address already in use` / port 5055 busy | another copy is running: stop it, or use `--port 5056` |
| `ModuleNotFoundError: flask` | you are not using the venv's Python; use `.venv/bin/python` or `.venv\Scripts\python` |
| `python3: command not found` (macOS) | install Python 3 from python.org or `brew install python` |
| `py` not found (Windows) | install Python from python.org with "Add python.exe to PATH" ticked, then use `python` |
| Pillow fails to build | upgrade pip first (step above), then reinstall; Pillow ships prebuilt wheels |
| The phone frame shows an error or old data | click "Ripristina dati", or restart with `--reset` |
| The page looks stale after a change | hard reload (Cmd+Shift+R / Ctrl+F5); Python changes need a server restart (no auto-reload) |

**Do not install `rembg`** (the optional background-removal library mentioned in Prestami's code). It
is large, not needed, and the app works without it: photos just get a white frame.

## 2. Rules for this repository

- **Never edit anything inside `prestami/`.** It is a snapshot of the real project (commit in
  `prestami/SNAPSHOT.txt`). The project itself lives in its own repository. To refresh the snapshot
  after the project changes: `python tools/sync_prestami.py <path-to-prestami-repo>`, then
  `python guida.py --check` and fix any anchor it reports in `contenuti/`.
- Do not commit or push unless the user asks you to. Never commit `.venv/` or `prestami/instance/`.
- Content lives in `contenuti/*.md`. If you add or change a step, run `python guida.py --check`.

### Content format (for editing `contenuti/`)

- `NN-name.md`: `# Chapter title`, then `area:` (`dati`, `interfaccia`, `server`, `tutti`) and
  `summary:`, then an intro. Each `## Step title` is followed by meta lines, then Markdown text.
- `code: file | first line text | last line text`. Anchors are text contained in the line, not line
  numbers. The first anchor must match exactly one line. `A > B` means "the first line containing B
  after the line containing A". The last part can be `+N` (N lines after the first).
- Optional meta: `mark: text ;; text` (lines to highlight), `app: /path` (page shown in the phone),
  `highlight: css-selector`, `login: fede|none`, `flow: browser > js > flask > python > db > jinja`.
- Every circle named in `flow:` needs an `on-<circle>: file | first | last` line (for example
  `on-db: app.py | def login(): > user = get_db().execute( | ).fetchone()`): it is the code shown
  when the student clicks that circle. `--check` fails if one is missing.
- Callouts: `:::orale`, `:::risposta`, `:::metafora`, `:::paradigma`, `:::corso`, `:::oltre`,
  `:::trappola`, `:::nota`, each closed by `:::`.
- `domande.md`: oral questions (`## question`, `area:`, `code:`, a `:::risposta` block in English,
  then an Italian explanation). `argomenti.md`: course topics with `slide:` (deck and PDF page).

## 3. Being a tutor

When the user asks about Prestami ("dov'è il login?", "cosa fa questa funzione?", "interrogami"):

1. **Point to the exact code**: file, function and line numbers, read from `prestami/`. For example:
   "`app.py`, `login_required`, righe 85-98".
2. **Explain in Italian**, starting from what the code does for the user, then how. Assume they know
   basic programming (no need to explain an `if` or a loop); focus on the web concepts and the
   paradigms: request/response, routes, templates, sessions, SQL joins and constraints, DOM, events,
   async fetch, CSS layout, security.
3. **Give the English sentence** they can say at the oral (2-3 sentences, simple words, the correct
   technical terms). The `:::orale` blocks in `contenuti/` are good models.
4. **Say if it is in the course slides** or beyond them. `contenuti/argomenti.md` maps each topic to
   the slide deck and page; topics marked "non nelle slide" (Flask, SQL, flexbox, grid, fetch, …)
   must still be explained confidently, because the project uses them.
5. To quiz them, use `contenuti/domande.md`: ask the English question, wait for their answer, then
   compare it with the `:::risposta` block and point out what was missing. Prefer questions from
   their area (`area:`), plus the `tutti` ones.

Exam context: the project and the oral are worth 50% of the course grade. Grading criteria (project
guide p. 2-3): code quality 6, collaboration 6, presentation 6, course knowledge 6, innovation 2,
UX 2, deployment and maintenance 2. Every member must be able to explain any part of the code.

## 4. Repository map

```
guida.py               start here: one server, Prestami at "/", the guide at "/guida"
guide/content.py       reads contenuti/*.md, resolves code anchors to line numbers
guide/tracing.py       records each Prestami request (route, SQL with caller line, template, response)
guide/server.py        the guide's JSON API (/guida/api/content, source, trace, whoami, reset)
static/                the guide's interface (index.html, css/, js/ as ES modules, no libraries)
contenuti/             all the text: chapters, oral questions, course topics
prestami/              snapshot of the app (do not edit)
tools/sync_prestami.py refreshes the snapshot
tests/                 pytest: anchors resolve, API works, source whitelist, tracing, reset
```
