"""
The guide's own small Flask app, mounted at /guida next to Prestami.

    /guida/                 the page (static/index.html)
    /guida/api/content      chapters and questions, with code ranges resolved
    /guida/api/source       the text of one project file
    /guida/api/trace        what Prestami did since the last poll
    /guida/api/whoami       who is logged in to Prestami in this browser
    /guida/api/reset        recreate the demo data
"""

from pathlib import Path

from flask import Flask, abort, jsonify, request, send_from_directory

from guide.content import (ContentError, language_of, list_sources, load_chapters,
                           load_questions, load_topics, read_source)

ROOT = Path(__file__).resolve().parent.parent


def create_guide_app(prestami, tracer, project_dir, seed_database, demo):
    """prestami: the Prestami Flask app; demo: {users, password} of the seed."""
    guide = Flask(__name__, static_folder=str(ROOT / "static"), static_url_path="/static")
    content_dir = ROOT / "contenuti"

    @guide.after_request
    def no_cache(response):
        # The guide changes often while studying: never serve old copies.
        response.headers["Cache-Control"] = "no-store"
        return response

    @guide.route("/")
    def page():
        return send_from_directory(ROOT / "static", "index.html")

    @guide.route("/api/content")
    def content():
        try:
            chapters = load_chapters(content_dir, project_dir)
            questions = load_questions(content_dir, project_dir)
            topics = load_topics(content_dir, project_dir)
        except ContentError as problem:
            return jsonify(error=str(problem)), 500
        snapshot = Path(project_dir, "SNAPSHOT.txt")
        return jsonify(
            chapters=chapters,
            questions=questions,
            topics=topics,
            files=list_sources(project_dir),
            demo=demo,
            snapshot=snapshot.read_text().splitlines()[0] if snapshot.exists() else "",
        )

    @guide.route("/api/source")
    def source():
        path = request.args.get("path", "")
        try:
            text = read_source(project_dir, path)
        except FileNotFoundError:
            abort(404)
        return jsonify(path=path, text=text, language=language_of(path))

    @guide.route("/api/trace")
    def trace():
        after = request.args.get("after", "0")
        return jsonify(events=tracer.since(int(after) if after.isdigit() else 0))

    @guide.route("/api/whoami")
    def whoami():
        # Read Prestami's own (signed) session cookie with Prestami's key.
        session = prestami.session_interface.open_session(prestami, request)
        user_id = session.get("user_id") if session else None
        username = None
        if user_id is not None:
            with prestami.app_context():
                from db import get_db
                row = get_db().execute("SELECT username FROM users WHERE id = ?",
                                       (user_id,)).fetchone()
                username = row["username"] if row else None
        return jsonify(username=username)

    @guide.route("/api/reset", methods=["POST"])
    def reset():
        with prestami.app_context():
            seed_database()
        tracer.clear()
        return jsonify(ok=True)

    return guide
