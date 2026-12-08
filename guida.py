"""
Prestami, the interactive guide.

One command starts one local server with two things inside:

    http://127.0.0.1:5055/guida/   the guide (code on the left, app on the right)
    http://127.0.0.1:5055/         the real Prestami app (a copy, in prestami/)

Usage:
    python guida.py                 start (and open the browser)
    python guida.py --port 5056     use another port
    python guida.py --reset         recreate the demo data, then start
    python guida.py --check         only check that every chapter points to real code
    python guida.py --no-browser    do not open the browser
"""

import argparse
import sys
import threading
import webbrowser
from pathlib import Path

ROOT = Path(__file__).resolve().parent
PROJECT_DIR = ROOT / "prestami"

# Prestami's modules (app, db, loans, …) are imported from the copy in prestami/.
sys.path.insert(0, str(PROJECT_DIR))

from werkzeug.middleware.dispatcher import DispatcherMiddleware  # noqa: E402

from guide.content import ContentError, load_chapters, load_questions, load_topics  # noqa: E402
from guide.server import create_guide_app  # noqa: E402
from guide.tracing import Tracer  # noqa: E402


def build(database=None):
    """Return (wsgi_app, prestami_app, guide_app). Built once per process."""
    import app as prestami_module
    import db as prestami_db
    import seed as prestami_seed

    prestami = prestami_module.app
    if database:
        prestami.config["DATABASE"] = database

    if "guida" not in prestami.extensions:
        tracer = Tracer(prestami, PROJECT_DIR, prestami_db.get_db)
        guide = create_guide_app(
            prestami, tracer, PROJECT_DIR, prestami_seed.seed_database,
            demo={"users": prestami_seed.USERS, "password": prestami_seed.DEMO_PASSWORD},
        )
        prestami.extensions["guida"] = (tracer, guide)
    tracer, guide = prestami.extensions["guida"]

    # The whole site: Prestami at "/", the guide at "/guida".
    # Same address and port, so the guide can look inside the app's page.
    wsgi = DispatcherMiddleware(prestami.wsgi_app, {"/guida": guide})
    return wsgi, prestami, guide


def check_content():
    """Print how many steps and questions there are, or what is broken."""
    try:
        chapters = load_chapters(ROOT / "contenuti", PROJECT_DIR)
        questions = load_questions(ROOT / "contenuti", PROJECT_DIR)
        topics = load_topics(ROOT / "contenuti", PROJECT_DIR)
    except ContentError as problem:
        print(f"PROBLEM: {problem}")
        return False
    steps = sum(len(chapter["steps"]) for chapter in chapters)
    print(f"OK: {len(chapters)} chapters, {steps} steps, {len(questions)} questions, {len(topics)} course topics.")
    return True


def main():
    parser = argparse.ArgumentParser(description="Prestami interactive guide")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=5055)
    parser.add_argument("--reset", action="store_true", help="recreate the demo data")
    parser.add_argument("--check", action="store_true", help="only check the chapters")
    parser.add_argument("--no-browser", action="store_true")
    options = parser.parse_args()

    if options.check:
        sys.exit(0 if check_content() else 1)

    wsgi, prestami, _ = build()

    database = Path(prestami.config["DATABASE"])
    if options.reset or not database.exists():
        import seed
        with prestami.app_context():
            seed.seed_database()
        print("Demo data ready (users fede, giulia, marco, sara, luca; password password123).")

    if not check_content():
        print("The guide will open, but fix the problem above.")

    url = f"http://{'127.0.0.1' if options.host == '0.0.0.0' else options.host}:{options.port}/guida/"
    print(f"\n  Guide:    {url}\n  Prestami: {url[:-6]}\n\n  Stop with Ctrl+C.\n")
    if not options.no_browser:
        threading.Timer(1.0, webbrowser.open, [url]).start()

    from werkzeug.serving import run_simple
    run_simple(options.host, options.port, wsgi, threaded=True, use_reloader=False)


if __name__ == "__main__":
    main()
