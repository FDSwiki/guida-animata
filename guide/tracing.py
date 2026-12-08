"""
Live tracing: record what the real Prestami app does for every request.

For each request the guide shows:
  - method and URL, and whether it was a page load or a fetch() from JavaScript
  - the route function that answered (file and lines, found with inspect)
  - every SQL statement, with the file and line of the db.execute() that ran it
  - the template rendered, the status code, the redirect, the JSON answer

None of this changes Prestami's code: we only attach hooks from outside
(before_request, after_request, teardown_request, the template_rendered signal
and SQLite's trace callback).
"""

import inspect
import itertools
import threading
import time
import traceback
from collections import deque
from pathlib import Path

from flask import g, request, template_rendered

HIDDEN_FIELDS = {"password", "confirm"}


class Tracer:
    def __init__(self, app, project_dir, get_db, limit=300):
        self.app = app
        self.project_dir = str(Path(project_dir).resolve())
        self.get_db = get_db
        self.events = deque(maxlen=limit)
        self.ids = itertools.count(1)
        self.lock = threading.Lock()

        # Run first, before Prestami's own load_logged_in_user, so that its
        # "SELECT * FROM users" is recorded too.
        app.before_request_funcs.setdefault(None, []).insert(0, self.start)
        app.after_request(self.finish)
        app.teardown_request(self.store)
        template_rendered.connect(self.on_template, app)

    # --- helpers ------------------------------------------------------------

    def relative(self, filename):
        """'/…/prestami/app.py' -> 'app.py', or None if outside the project."""
        filename = str(Path(filename).resolve())
        if not filename.startswith(self.project_dir):
            return None
        return Path(filename).relative_to(self.project_dir).as_posix()

    def view_source(self, endpoint):
        """File and lines of the function that handles an endpoint."""
        view = self.app.view_functions.get(endpoint)
        if view is None:
            return None
        function = inspect.unwrap(view)   # skip the login_required wrapper
        try:
            lines, start = inspect.getsourcelines(function)
            file = self.relative(inspect.getsourcefile(function))
        except (OSError, TypeError):
            return None
        if file is None:
            return None
        return {"file": file, "start": start, "end": start + len(lines) - 1,
                "function": function.__name__}

    # --- hooks --------------------------------------------------------------

    def start(self):
        if request.path.startswith("/static/"):
            return
        mode = request.headers.get("Sec-Fetch-Mode", "")
        wants_json = request.accept_mimetypes.best == "application/json"
        event = {
            "method": request.method,
            "path": request.full_path.rstrip("?"),
            "kind": "page" if mode == "navigate" else ("fetch" if mode or wants_json else "page"),
            "by_guide": request.headers.get("X-Guida") == "1",
            "endpoint": request.endpoint,
            "source": self.view_source(request.endpoint),
            "form": {key: ("••••••" if key in HIDDEN_FIELDS else value[:120])
                     for key, value in request.form.items()},
            "files": [f.filename for f in request.files.values() if f.filename],
            "sql": [],
            "templates": [],
            "started": time.time(),
        }
        g._guida_event = event
        connection = self.get_db()
        connection.set_trace_callback(lambda statement: self.on_sql(event, statement))

    def on_sql(self, event, statement):
        """Called by SQLite for every statement: find who called execute()."""
        caller = None
        for frame in reversed(traceback.extract_stack()[:-1]):
            file = self.relative(frame.filename)
            if file:
                caller = {"file": file, "line": frame.lineno, "function": frame.name}
                break
        text = " ".join(statement.split())
        event["sql"].append({"text": text[:600], "caller": caller})

    def on_template(self, sender, template, context, **extra):
        event = g.get("_guida_event")
        if event is not None and template.name:
            event["templates"].append(template.name)

    def finish(self, response):
        event = g.get("_guida_event")
        if event is not None:
            event["status"] = response.status_code
            event["location"] = response.headers.get("Location")
            event["content_type"] = response.mimetype
            if response.is_json:
                event["json"] = response.get_data(as_text=True)[:1500]
        return response

    def store(self, error=None):
        event = g.pop("_guida_event", None)
        if event is None:
            return
        event["ms"] = round((time.time() - event.pop("started")) * 1000)
        event.setdefault("status", 500)
        with self.lock:
            event["id"] = next(self.ids)
            self.events.append(event)

    # --- reading ------------------------------------------------------------

    def since(self, after):
        with self.lock:
            return [event for event in self.events if event["id"] > after]

    def clear(self):
        with self.lock:
            self.events.clear()
