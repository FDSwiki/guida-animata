"""The guide's pages and API, and the live trace of Prestami's requests."""

import json

from conftest import login


def body(response):
    return json.loads(response.get_data(as_text=True))


def test_guide_page_and_app_are_both_served(client):
    assert client.get("/guida/").status_code == 200
    assert client.get("/login").status_code == 200


def test_content_api(client):
    data = body(client.get("/guida/api/content"))
    assert data["chapters"] and data["questions"] and data["topics"]
    assert "app.py" in data["files"]
    assert data["demo"]["password"] == "password123"


def test_source_api_reads_project_files(client):
    data = body(client.get("/guida/api/source?path=app.py"))
    assert data["language"] == "python"
    assert "def login_required" in data["text"]


def test_source_api_refuses_anything_else(client):
    for path in ["../guida.py", "/etc/passwd", "instance/prestami.sqlite", "app.pyc", ""]:
        assert client.get(f"/guida/api/source?path={path}").status_code == 404, path


def test_whoami_follows_the_app_session(client):
    assert body(client.get("/guida/api/whoami"))["username"] is None
    login(client, "giulia")
    assert body(client.get("/guida/api/whoami"))["username"] == "giulia"


def test_trace_records_route_sql_and_template(client):
    login(client)
    client.get("/loans/2")
    events = body(client.get("/guida/api/trace?after=0"))["events"]
    page = [event for event in events if event["path"] == "/loans/2"][-1]

    assert page["endpoint"] == "loan_detail"
    assert page["source"]["file"] == "app.py"
    assert page["source"]["function"] == "loan_detail"
    assert "loans/detail.html" in page["templates"]
    callers = {(query["caller"]["file"], query["caller"]["function"]) for query in page["sql"]}
    assert ("app.py", "load_logged_in_user") in callers
    assert ("app.py", "get_visible_loan") in callers


def test_trace_masks_passwords(client):
    login(client)
    events = body(client.get("/guida/api/trace?after=0"))["events"]
    posted = [event for event in events if event["path"] == "/login"][-1]
    assert "password123" not in json.dumps(posted)


def test_trace_records_a_fetch_with_its_json(client):
    login(client)
    client.post("/loans/2/return", headers={"Accept": "application/json", "Sec-Fetch-Mode": "cors"})
    events = body(client.get("/guida/api/trace?after=0"))["events"]
    fetch = [event for event in events if event["path"] == "/loans/2/return"][-1]

    assert fetch["kind"] == "fetch"
    assert fetch["status"] == 200
    assert json.loads(fetch["json"])["ok"] is True
    assert any("UPDATE loans SET returned_at" in query["text"] for query in fetch["sql"])


def test_trace_after_only_returns_newer_events(client):
    client.get("/login")
    events = body(client.get("/guida/api/trace?after=0"))["events"]
    last = events[-1]["id"]
    assert body(client.get(f"/guida/api/trace?after={last}"))["events"] == []


def test_reset_restores_the_demo_data(client, site):
    login(client)
    client.post("/loans/2/return", headers={"Accept": "application/json"})
    client.post("/guida/api/reset")

    _, prestami = site
    with prestami.app_context():
        from db import get_db
        returned = get_db().execute("SELECT returned_at FROM loans WHERE id = 2").fetchone()[0]
    assert returned is None
    assert body(client.get("/guida/api/trace?after=0"))["events"] == []
