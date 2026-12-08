"""
Copy the Prestami project into this repository (folder prestami/).

The guide shows the real code and runs the real app, so it carries a
snapshot of the project. Run this every time the project changes:

    python tools/sync_prestami.py ../prestami

Only the files tracked by git are copied (no database, no venv, no
photos uploaded while testing). The commit of the snapshot is written
to prestami/SNAPSHOT.txt. Afterwards run `python -m pytest`: it fails if
a chapter points to code that no longer exists.
"""

import shutil
import subprocess
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TARGET = ROOT / "prestami"


def main():
    source = Path(sys.argv[1] if len(sys.argv) > 1 else ROOT.parent / "prestami").resolve()
    if not (source / "app.py").exists():
        sys.exit(f"{source} does not look like the Prestami folder (no app.py).")

    files = subprocess.run(
        ["git", "ls-files"], cwd=source, capture_output=True, text=True, check=True
    ).stdout.split()
    commit = subprocess.run(
        ["git", "rev-parse", "--short", "HEAD"], cwd=source, capture_output=True, text=True
    ).stdout.strip() or "unknown"

    if TARGET.exists():
        shutil.rmtree(TARGET)
    for name in files:
        destination = TARGET / name
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source / name, destination)

    (TARGET / "SNAPSHOT.txt").write_text(
        f"Copy of the Prestami project, commit {commit}, taken on {date.today()}.\n"
        "Do not edit these files here: change the project, then run\n"
        "python tools/sync_prestami.py <path-to-prestami>\n"
    )
    print(f"Copied {len(files)} files from {source} (commit {commit}).")


if __name__ == "__main__":
    main()
