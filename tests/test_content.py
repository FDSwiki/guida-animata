"""The chapters, questions and topics must point to real lines of the copied project."""

import pytest

from guida import PROJECT_DIR, ROOT
from guide.content import ContentError, load_chapters, load_questions, load_topics, resolve_code

CONTENT = ROOT / "contenuti"


def test_every_anchor_resolves():
    chapters = load_chapters(CONTENT, PROJECT_DIR)
    questions = load_questions(CONTENT, PROJECT_DIR)
    topics = load_topics(CONTENT, PROJECT_DIR)
    assert len(chapters) >= 9
    assert sum(len(chapter["steps"]) for chapter in chapters) >= 80
    assert len(questions) >= 40
    assert len(topics) >= 20


def test_every_range_is_inside_its_file():
    for chapter in load_chapters(CONTENT, PROJECT_DIR):
        for step in chapter["steps"]:
            code = step.get("code")
            if not code:
                continue
            lines = (PROJECT_DIR / code["file"]).read_text(encoding="utf-8").splitlines()
            assert 1 <= code["start"] <= code["end"] <= len(lines), step["title"]


def test_every_question_has_an_english_answer():
    for question in load_questions(CONTENT, PROJECT_DIR):
        assert "callout-risposta" in question["html"], question["title"]


def test_chained_and_relative_anchors():
    cache = {}
    plain = resolve_code(PROJECT_DIR, "app.py | def login_required(view): | return wrapped_view", cache)
    assert plain["file"] == "app.py" and plain["end"] > plain["start"]

    relative = resolve_code(PROJECT_DIR, "app.py | def login_required(view): | +3", cache)
    assert relative["end"] == relative["start"] + 3

    chained = resolve_code(PROJECT_DIR, 'app.py | def login( > "SELECT * FROM users WHERE username = ?" | +0', cache)
    line = (PROJECT_DIR / "app.py").read_text(encoding="utf-8").splitlines()[chained["start"] - 1]
    assert "SELECT * FROM users WHERE username = ?" in line


def test_ambiguous_anchor_is_rejected():
    with pytest.raises(ContentError, match="exactly 1"):
        resolve_code(PROJECT_DIR, "tests/conftest.py | @pytest.fixture | +1", {})


def test_missing_anchor_is_rejected():
    with pytest.raises(ContentError):
        resolve_code(PROJECT_DIR, "app.py | this line does not exist anywhere | +1", {})


def test_every_flow_circle_has_its_code():
    for chapter in load_chapters(CONTENT, PROJECT_DIR):
        for step in chapter["steps"]:
            if "flow" in step:
                assert set(step["nodes"]) == set(step["flow"]), step["title"]


def test_a_circle_without_code_is_rejected(tmp_path):
    (tmp_path / "01-x.md").write_text(
        "# X\narea: tutti\nsummary: s\n\n## Step\ncode: app.py | @app.route(\"/\") | +1\n"
        "flow: browser > flask\non-flask: app.py | @app.route(\"/\") | +1\n\ntext\n",
        encoding="utf-8")
    with pytest.raises(ContentError, match="on-browser"):
        load_chapters(tmp_path, PROJECT_DIR)
