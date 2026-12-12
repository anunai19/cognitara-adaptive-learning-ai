"""Create a consistent, verified backup copy of a COGNITARA SQLite database.

The source database is opened READ-ONLY and is never modified, migrated or
vacuumed. SQLite's online backup API produces a single consistent snapshot even
if the app is running.

Usage (PowerShell, from the project folder):

    .\\.venv\\Scripts\\python.exe scripts\\db_backup.py
    .\\.venv\\Scripts\\python.exe scripts\\db_backup.py --source cognitara.db --dest backups\\cognitara_manual.db

Restore (only while the app is STOPPED):

    Close every process using the database, then copy the backup file over the
    live file. Never restore over a running app.

Exit codes: 0 = success, 1 = failure (message on stderr).
"""

from __future__ import annotations

import argparse
import os
import sqlite3
import sys
from datetime import datetime

TABLES = (
    "students",
    "attempts",
    "question_results",
    "concept_performance",
    "practice_assignments",
    "learning_selections",
    "learning_progress",
)

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _default_source() -> str:
    return os.environ.get("COGNITARA_DB", os.path.join(BASE_DIR, "cognitara.db"))


def _default_dest(source: str) -> str:
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    folder = os.path.join(BASE_DIR, "backups")
    name = os.path.splitext(os.path.basename(source))[0]
    return os.path.join(folder, "%s_%s.db" % (name, stamp))


def _counts(path: str) -> dict:
    connection = sqlite3.connect("file:%s?mode=ro&immutable=1" % path, uri=True)
    try:
        counts = {}
        for table in TABLES:
            try:
                counts[table] = connection.execute(
                    "SELECT COUNT(*) FROM %s" % table
                ).fetchone()[0]
            except sqlite3.Error:
                counts[table] = "n/a"
        return counts
    finally:
        connection.close()


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Back up a COGNITARA SQLite database safely.")
    parser.add_argument("--source", default=_default_source(), help="database to read (default: COGNITARA_DB or ./cognitara.db)")
    parser.add_argument("--dest", default=None, help="destination file (default: backups/<name>_<timestamp>.db)")
    args = parser.parse_args(argv)

    source = os.path.abspath(args.source)
    if not os.path.isfile(source):
        print("ERROR: source database not found: %s" % source, file=sys.stderr)
        return 1

    dest = os.path.abspath(args.dest) if args.dest else _default_dest(source)
    if os.path.exists(dest):
        print("ERROR: destination already exists, refusing to overwrite: %s" % dest, file=sys.stderr)
        return 1

    os.makedirs(os.path.dirname(dest), exist_ok=True)

    try:
        src = sqlite3.connect("file:%s?mode=ro" % source, uri=True)
        try:
            dst = sqlite3.connect(dest)
            try:
                src.backup(dst)
                dst.commit()
            finally:
                dst.close()
        finally:
            src.close()
    except sqlite3.Error as exc:
        print("ERROR: backup failed: %s" % exc, file=sys.stderr)
        try:
            if os.path.exists(dest):
                os.remove(dest)
        except OSError:
            pass
        return 1

    check = sqlite3.connect("file:%s?mode=ro&immutable=1" % dest, uri=True)
    try:
        integrity = check.execute("PRAGMA integrity_check").fetchone()[0]
    finally:
        check.close()

    if integrity != "ok":
        print("ERROR: backup failed integrity check: %s" % integrity, file=sys.stderr)
        return 1

    print("Backup written: %s" % dest)
    print("Integrity: ok")
    for table, count in _counts(dest).items():
        print("  %-22s %s" % (table, count))
    print("Source database was opened read-only and was not modified.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
