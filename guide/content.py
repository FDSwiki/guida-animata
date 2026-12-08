"""
Read the guide's chapters (contenuti/*.md) and turn them into data for the page.

A chapter is a Markdown file. Every "## " heading is one step of the tour.
Right under the heading, "key: value" lines say what to show:

    ## The users table
    code: schema.sql | CREATE TABLE users | );
    mark: UNIQUE COLLATE NOCASE ;; DEFAULT CURRENT_TIMESTAMP
    app: /friends
    highlight: .people
    login: fede
    flow: browser > flask > db > jinja > browser

    Text of the step, in Markdown...

    :::orale
    What to say at the exam, in English.
    :::

"code" never contains line numbers: it names the first line by a piece of its
text (which must appear on exactly ONE line of the file) and the last line by a
piece of text found at or after it ("+N" means N lines after the first).
So when the project changes, the guide follows the code instead of pointing
at the wrong lines; and if a piece of text disappears, the tests fail.
"""

import html
import re
from pathlib import Path

CALLOUT_LABELS = {
    "orale": "All'orale, in inglese",
    "risposta": "Risposta (in inglese)",
    "metafora": "In parole semplici",
    "paradigma": "Paradigma",
    "corso": "Nelle slide del corso",
    "oltre": "Oltre le slide",
    "trappola": "Domanda trabocchetto",
    "nota": "Nota",
}

FLOW_NODES = {"browser", "js", "flask", "python", "db", "jinja"}


class ContentError(Exception):
    """A chapter points to code that does not exist (or is ambiguous)."""


# ---------------------------------------------------------------------------
# Source files of the project
# ---------------------------------------------------------------------------

SOURCE_SUFFIXES = {".py", ".sql", ".html", ".js", ".css", ".md", ".txt"}
SKIPPED_PARTS = {"instance", "__pycache__", ".venv", ".pytest_cache"}

LANGUAGES = {".py": "python", ".sql": "sql", ".html": "html", ".js": "js",
             ".css": "css", ".md": "markdown", ".txt": "text"}


def list_sources(project_dir):
    """Every readable source file of the project, as paths relative to it."""
    project_dir = Path(project_dir)
    files = []
    for path in sorted(project_dir.rglob("*")):
        relative = path.relative_to(project_dir)
        if (path.is_file() and path.suffix in SOURCE_SUFFIXES
                and not SKIPPED_PARTS.intersection(relative.parts)
                and "uploads" not in relative.parts):
            files.append(relative.as_posix())
    return files


def read_source(project_dir, relative):
    """Text of one source file. Only files from list_sources() can be read."""
    if relative not in list_sources(project_dir):
        raise FileNotFoundError(relative)
    return (Path(project_dir) / relative).read_text(encoding="utf-8")


def language_of(relative):
    return LANGUAGES.get(Path(relative).suffix, "text")


# ---------------------------------------------------------------------------
# Anchors: "file | first line text | last line text"
# ---------------------------------------------------------------------------

def resolve_code(project_dir, spec, cache):
    """Turn 'app.py | def login | return render' into {file, start, end} (1-based)."""
    parts = [part.strip() for part in spec.split(" | ")]
    if len(parts) not in (2, 3):
        raise ContentError(f"code: expected 'file | first | last', got {spec!r}")
    file, first = parts[0], parts[1]
    last = parts[2] if len(parts) == 3 else None

    if file not in cache:
        try:
            cache[file] = read_source(project_dir, file).splitlines()
        except FileNotFoundError:
            raise ContentError(f"code: the file {file!r} does not exist")
    lines = cache[file]

    # "A > B" means: the first line with B after the (unique) line with A.
    chain = [part.strip() for part in first.split(" > ")]
    hits = [number for number, line in enumerate(lines) if chain[0] in line]
    if len(hits) != 1:
        raise ContentError(f"code: {chain[0]!r} is on {len(hits)} lines of {file}, it must be on exactly 1")
    start = hits[0]
    for text in chain[1:]:
        start = next((n for n in range(start, len(lines)) if text in lines[n]), None)
        if start is None:
            raise ContentError(f"code: {text!r} not found after {chain[0]!r} in {file}")

    if last is None:
        end = start
    elif re.fullmatch(r"\+[0-9]+", last):
        end = min(start + int(last[1:]), len(lines) - 1)
    else:
        # The last line can be a chain too: "</section> > {% endblock %}".
        end = start
        for text in (part.strip() for part in last.split(" > ")):
            end = next((n for n in range(end, len(lines)) if text in lines[n]), None)
            if end is None:
                raise ContentError(f"code: {last!r} not found after {first!r} in {file}")
    return {"file": file, "start": start + 1, "end": end + 1}


def resolve_marks(spec, code, cache):
    """Line numbers (inside the code range) of the lines to underline."""
    lines = cache[code["file"]]
    marks = []
    for text in (part.strip() for part in spec.split(";;")):
        number = next((n for n in range(code["start"] - 1, code["end"]) if text in lines[n]), None)
        if number is None:
            raise ContentError(f"mark: {text!r} is not inside {code['file']} "
                               f"lines {code['start']}-{code['end']}")
        marks.append(number + 1)
    return marks


# ---------------------------------------------------------------------------
# A tiny Markdown: paragraphs, lists, code blocks, callouts, inline styles
# ---------------------------------------------------------------------------

def inline(text):
    """**bold**, *italic*, `code` and [links](url), with HTML escaped."""
    pieces = text.split("`")
    out = []
    for index, piece in enumerate(pieces):
        if index % 2 == 1:
            out.append(f"<code>{html.escape(piece)}</code>")
            continue
        piece = html.escape(piece, quote=False)
        piece = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", piece)
        piece = re.sub(r"(?<![\w*])\*(?!\s)(.+?)(?<!\s)\*(?![\w*])", r"<em>\1</em>", piece)
        piece = re.sub(r"\[([^\]]+)\]\((https?://[^)\s]+)\)",
                       r'<a href="\2" target="_blank" rel="noopener">\1</a>', piece)
        out.append(piece)
    return "".join(out)


def markdown(text):
    """Convert our small Markdown to HTML."""
    out = []
    lines = text.strip("\n").splitlines()
    i = 0
    while i < len(lines):
        line = lines[i]
        stripped = line.strip()

        if not stripped:
            i += 1
        elif stripped.startswith(":::"):
            kind = stripped[3:].strip() or "nota"
            body = []
            i += 1
            while i < len(lines) and lines[i].strip() != ":::":
                body.append(lines[i])
                i += 1
            i += 1
            label = CALLOUT_LABELS.get(kind, kind.capitalize())
            out.append(f'<aside class="callout callout-{kind}"><p class="callout-label">{label}</p>'
                       f"{markdown(chr(10).join(body))}</aside>")
        elif stripped.startswith("```"):
            body = []
            i += 1
            while i < len(lines) and not lines[i].strip().startswith("```"):
                body.append(lines[i])
                i += 1
            i += 1
            out.append(f"<pre class='snippet'><code>{html.escape(chr(10).join(body))}</code></pre>")
        elif re.match(r"[-*] ", stripped):
            items = []
            while i < len(lines) and re.match(r"\s*[-*] ", lines[i]):
                item = lines[i].strip()[2:]
                i += 1
                while i < len(lines) and lines[i].startswith("  ") and lines[i].strip() \
                        and not re.match(r"\s*[-*] ", lines[i]):
                    item += " " + lines[i].strip()
                    i += 1
                items.append(f"<li>{inline(item)}</li>")
            out.append(f"<ul>{''.join(items)}</ul>")
        elif re.match(r"[0-9]+\. ", stripped):
            items = []
            while i < len(lines) and re.match(r"\s*[0-9]+\. ", lines[i]):
                item = re.sub(r"^\s*[0-9]+\. ", "", lines[i])
                i += 1
                while i < len(lines) and lines[i].startswith("   ") and lines[i].strip():
                    item += " " + lines[i].strip()
                    i += 1
                items.append(f"<li>{inline(item)}</li>")
            out.append(f"<ol>{''.join(items)}</ol>")
        elif stripped.startswith("### "):
            out.append(f"<h4>{inline(stripped[4:])}</h4>")
            i += 1
        else:
            paragraph = []
            while i < len(lines) and lines[i].strip() and not re.match(
                    r"\s*([-*] |[0-9]+\. |:::|```|### )", lines[i]):
                paragraph.append(lines[i].strip())
                i += 1
            out.append(f"<p>{inline(' '.join(paragraph))}</p>")
    return "\n".join(out)


# ---------------------------------------------------------------------------
# Chapters and questions
# ---------------------------------------------------------------------------

META = re.compile(r"^([a-z][a-z-]*):\s*(.*)$")


def split_meta(block):
    """Separate the 'key: value' lines at the top of a block from its body."""
    lines = block.splitlines()
    meta = {}
    i = 0
    while i < len(lines) and META.match(lines[i]):
        key, value = META.match(lines[i]).groups()
        meta[key] = value.strip()
        i += 1
    return meta, "\n".join(lines[i:])


def build_step(heading, block, project_dir, cache, where):
    """One step (or question) with its code range resolved."""
    meta, body = split_meta(block.lstrip("\n"))
    step = {"title": inline(heading), "html": markdown(body)}
    try:
        if "code" in meta:
            step["code"] = resolve_code(project_dir, meta["code"], cache)
            if "mark" in meta:
                step["code"]["marks"] = resolve_marks(meta["mark"], step["code"], cache)
        if "flow" in meta:
            nodes = [node.strip() for node in meta["flow"].split(">")]
            unknown = [node for node in nodes if node not in FLOW_NODES]
            if unknown:
                raise ContentError(f"flow: unknown nodes {unknown}")
            step["flow"] = nodes
            # Each circle of the flow can be clicked: "on-flask: app.py | ... | ..."
            # says which code it shows. Every circle needs one.
            step["nodes"] = {}
            for node in dict.fromkeys(nodes):
                if f"on-{node}" not in meta:
                    raise ContentError(f"flow: missing 'on-{node}:' (the code shown when {node} is clicked)")
                step["nodes"][node] = resolve_code(project_dir, meta[f"on-{node}"], cache)
        extra = [key for key in meta if key.startswith("on-") and key[3:] not in step.get("flow", [])]
        if extra:
            raise ContentError(f"{extra}: not in this step's flow")
    except ContentError as problem:
        raise ContentError(f"{where} «{heading}»: {problem}")
    for key in ("app", "highlight", "login", "area", "tags", "slide"):
        if key in meta:
            step[key] = meta[key]
    return step


def load_chapters(content_dir, project_dir):
    """All tour chapters, in file name order."""
    cache = {}
    chapters = []
    for path in sorted(Path(content_dir).glob("[0-9]*.md")):
        text = path.read_text(encoding="utf-8")
        title_match = re.match(r"#\s+(.+)\n", text)
        if not title_match:
            raise ContentError(f"{path.name}: the first line must be '# Chapter title'")
        parts = re.split(r"^## (.+)$", text[title_match.end():], flags=re.MULTILINE)
        meta, intro = split_meta(parts[0].strip("\n"))
        steps = [build_step(parts[i], parts[i + 1], project_dir, cache, path.name)
                 for i in range(1, len(parts), 2)]
        chapters.append({
            "id": path.stem,
            "title": title_match.group(1).strip(),
            "area": meta.get("area", "tutti"),
            "summary": meta.get("summary", ""),
            "intro": markdown(intro),
            "steps": steps,
        })
    return chapters


def load_entries(path, project_dir, prefix):
    """A file made only of "## " entries (questions, course topics)."""
    path = Path(path)
    if not path.exists():
        return []
    cache = {}
    parts = re.split(r"^## (.+)$", path.read_text(encoding="utf-8"), flags=re.MULTILINE)
    entries = []
    for i in range(1, len(parts), 2):
        entry = build_step(parts[i], parts[i + 1], project_dir, cache, path.name)
        entry["id"] = f"{prefix}{len(entries) + 1}"
        entries.append(entry)
    return entries


def load_questions(content_dir, project_dir):
    """The exam questions (contenuti/domande.md)."""
    return load_entries(Path(content_dir) / "domande.md", project_dir, "q")


def load_topics(content_dir, project_dir):
    """Course topics and where they are in the code (contenuti/argomenti.md)."""
    return load_entries(Path(content_dir) / "argomenti.md", project_dir, "t")
