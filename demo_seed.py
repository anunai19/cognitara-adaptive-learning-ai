"""Create and seed a separate COGNITARA demonstration database.

Safety contract
---------------
* The real ``cognitara.db`` is NEVER opened for writing by this script.
* Only an explicitly safe demo path is allowed: a path whose basename is not
  ``cognitara.db`` and which is not inside a ``backup_*``/``backups`` folder.
* The demo database uses the existing schema and initialization logic in
  ``db.initialize_database()``. No schema or dependency is introduced.
* Normal application startup is unchanged. The demo is selected at start time
  with the existing ``COGNITARA_DB`` environment variable.

Usage (PowerShell, from the project root)::

    .\\.venv\\Scripts\\python.exe demo_seed.py --reset

Then start the app against the demo database with the commands printed by the
script (also documented in DEMO.md).
"""

from __future__ import annotations

import argparse
import os
import sys

import db
import engine

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
REAL_DB_PATH = os.path.join(BASE_DIR, "cognitara.db")
DEMO_DB_PATH = os.path.join(BASE_DIR, "demo_cognitara.db")
DEMO_STUDENT = "Demo Student"
DEMO_TOPIC = "recursion"

# Deterministic, explainable demonstration data.
# Each entry: (topic, diagnostic correct-answer counts per concept, practice plan)
# A concept omitted from the diagnostic map is answered fully correctly.
# ``None`` for the practice plan means "diagnostic only" for that topic.
DEMO_PLAN = (
    (
        "recursion",
        {"base_case": 0, "call_stack": 0},
        {},  # practice: every answer correct
    ),
    (
        "arrays",
        {"arr_indexing": 0, "arr_searching": 0},
        None,  # diagnostic only; leaves a live "practice pending" state
    ),
)

SIDECAR_SUFFIXES = ("-wal", "-shm", "-journal")


class UnsafeDemoPath(ValueError):
    """Raised when a path could touch the real database or a backup."""


def _resolved(path: str) -> str:
    return os.path.realpath(os.path.abspath(path))


def _assert_safe_target(path: str) -> str:
    """Reject the real database, anything named cognitara.db, and backups."""
    target = _resolved(path)
    real = _resolved(REAL_DB_PATH)
    if target == real:
        raise UnsafeDemoPath("Refusing to touch the real cognitara.db.")
    parts = [part.lower() for part in target.split(os.sep)]
    if os.path.basename(target).lower() == "cognitara.db":
        raise UnsafeDemoPath("Refusing to use a database named cognitara.db.")
    if any(part == "backups" or part.startswith("backup_") for part in parts):
        raise UnsafeDemoPath("Refusing to use a path inside a backup folder.")
    if os.path.isdir(target):
        raise UnsafeDemoPath("Demo database path is a directory: %s" % target)
    return target


def _remove_database(path: str) -> None:
    """Delete only the demo database and its SQLite sidecars."""
    for candidate in (path,) + tuple(path + suffix for suffix in SIDECAR_SUFFIXES):
        try:
            os.remove(candidate)
        except FileNotFoundError:
            pass


def _other_option(question) -> str:
    return "B" if question["answer"] != "B" else "A"


def _build_answers(stage, topic, correct_counts):
    """Build a deterministic answer set from per-concept correct counts."""
    bank = engine.question_bank(stage, topic)
    used = {}
    answers = []
    for question in bank:
        concept = question["category"]
        if concept in correct_counts:
            allowed = int(correct_counts[concept])
            seen = used.get(concept, 0)
            is_correct = seen < allowed
            used[concept] = seen + 1
        else:
            is_correct = True
        answers.append({
            "id": question["id"],
            "answer": question["answer"] if is_correct else _other_option(question),
        })
    return answers


def _record_stage(student, topic, stage, correct_counts):
    """Persist one attempt using the same rule engine the app uses."""
    answers = _build_answers(stage, topic, correct_counts)
    result = engine.evaluate_answers(answers, stage, expected_ids=None, topic=topic)
    weak_areas = engine.identify_weak_concepts(result["category_scores"])
    accuracy = {
        concept: values["correct"] / values["total"]
        for concept, values in result["category_scores"].items()
        if values["total"]
    }
    follow_up = engine.select_practice_questions(weak_areas, accuracy, topic=topic)
    follow_up_ids = [question["id"] for question in follow_up]

    db.save_attempt(
        student,
        stage,
        result["score"],
        result["total"],
        weak_areas,
        result["category_scores"],
        result["explanations"],
        topic,
        None,
    )
    db.save_practice_assignment(student, weak_areas, follow_up_ids, topic)

    return {
        "stage": stage,
        "score": result["score"],
        "total": result["total"],
        "percentage": result["percentage"],
        "weak_areas": weak_areas,
        "next_practice_ids": follow_up_ids,
    }


def seed_demo_database(path=DEMO_DB_PATH, student=DEMO_STUDENT, reset=False):
    """Create/seed a demo database at ``path`` and return a summary.

    ``db.DB_PATH`` is switched only for the duration of this call and always
    restored afterwards, so callers (including tests) keep their own database.
    """
    target = _assert_safe_target(path)
    if os.path.exists(target):
        if not reset:
            raise FileExistsError(
                "%s already exists. Re-run with --reset to rebuild the demo data."
                % target
            )
        _remove_database(target)

    original_path = db.DB_PATH
    try:
        db.DB_PATH = target
        db.initialize_database()
        db.upsert_student(student)

        summary = {"database": target, "student": student, "topics": []}
        for topic, diagnostic_counts, practice_counts in DEMO_PLAN:
            if not engine.valid_topic(topic):
                raise RuntimeError("Demo plan references an unknown topic: %s" % topic)
            entry = {
                "topic": topic,
                "topic_name": engine.topic_name(topic),
                "attempts": [],
            }
            entry["attempts"].append(
                _record_stage(student, topic, "diagnostic", diagnostic_counts)
            )
            if practice_counts is not None:
                entry["attempts"].append(
                    _record_stage(student, topic, "practice", practice_counts)
                )
            summary["topics"].append(entry)
        return summary
    finally:
        db.DB_PATH = original_path


def _print_summary(summary):
    print("COGNITARA demo database ready")
    print("  database:", summary["database"])
    print("  demo student:", summary["student"])
    for entry in summary["topics"]:
        print("  topic:", entry["topic_name"], "(%s)" % entry["topic"])
        for attempt in entry["attempts"]:
            print(
                "    %-10s %d/%d (%d%%) weak=%s"
                % (
                    attempt["stage"],
                    attempt["score"],
                    attempt["total"],
                    attempt["percentage"],
                    ", ".join(attempt["weak_areas"]) or "none",
                )
            )
    print()
    print("Start the demo in PowerShell (from this project folder):")
    print('  $env:COGNITARA_ENV = "development"')
    print('  $env:COGNITARA_DB = "%s"' % summary["database"])
    print('  .\\.venv\\Scripts\\python.exe app.py')
    print()
    print('On the onboarding screen, enter the name: %s' % summary["student"])
    print("Open http://127.0.0.1:5000/ (or COGNITARA_PORT if you set one).")


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Create/seed a separate COGNITARA demonstration database."
    )
    parser.add_argument(
        "--db",
        default=DEMO_DB_PATH,
        help="Demo database path (default: demo_cognitara.db next to app.py).",
    )
    parser.add_argument(
        "--student",
        default=DEMO_STUDENT,
        help="Demonstration student name (default: %(default)s).",
    )
    parser.add_argument(
        "--reset",
        action="store_true",
        help="Rebuild the demo database from scratch (demo path only).",
    )
    args = parser.parse_args(argv)

    try:
        summary = seed_demo_database(args.db, args.student, reset=args.reset)
    except UnsafeDemoPath as exc:
        print("ERROR: %s" % exc, file=sys.stderr)
        return 2
    except FileExistsError as exc:
        print("ERROR: %s" % exc, file=sys.stderr)
        return 1

    _print_summary(summary)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
