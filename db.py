"""
SQLite persistence layer for COGNITARA.

The original ``attempts`` table is kept in place so existing student records are
never lost. Topic support and duplicate protection are added with additive,
versioned migrations: CREATE TABLE IF NOT EXISTS, ALTER TABLE ADD COLUMN and
CREATE INDEX IF NOT EXISTS only. No table is dropped or recreated.
"""

from __future__ import annotations

import json
import os
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timedelta

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.environ.get("COGNITARA_DB", os.path.join(BASE_DIR, "cognitara.db"))
DEFAULT_TOPIC = "recursion"

# --- SQLite concurrency (Phase 1) -------------------------------------------
# Reasonable busy timeout: wait for a lock instead of failing immediately.
# Overridable via env without changing application code. No schema/data change.
BUSY_TIMEOUT_MS = int(os.environ.get("COGNITARA_DB_BUSY_TIMEOUT_MS", "30000"))
BUSY_TIMEOUT_SECONDS = max(0.0, BUSY_TIMEOUT_MS / 1000.0)

# WAL mode evaluation (Phase 1): WAL would improve reader/writer concurrency,
# BUT it permanently changes the on-disk database (journal_mode + -wal/-shm
# sidecar files), which conflicts with this phase's absolute requirement that
# the original cognitara.db is never modified and remains fully backward
# compatible with the existing verified backup. It also cannot be validated
# safely against the real student database here. DECISION: do NOT enable WAL.
# Keep the existing rollback-journal ("delete") mode; rely on a busy timeout +
# graceful locked handling instead. WAL can be enabled later, separately,
# against a verified copy. No table is rebuilt; no record is altered.
WAL_MODE_ENABLED = False


class DatabaseBusyError(RuntimeError):
    """Raised when SQLite cannot acquire a lock within the busy timeout."""


def _is_locked_error(exc: sqlite3.OperationalError) -> bool:
    message = str(exc).lower()
    return "locked" in message or "busy" in message


def timestamp():
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def get_db():
    # Per-request/per-use connection. Busy timeout avoids immediate
    # "database is locked" failures under light concurrency. Read-only safe;
    # this does not itself modify the database.
    connection = sqlite3.connect(
        DB_PATH,
        timeout=BUSY_TIMEOUT_SECONDS,
    )
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    connection.execute("PRAGMA busy_timeout = %d" % int(BUSY_TIMEOUT_MS))
    return connection


@contextmanager
def db_session():
    connection = get_db()
    try:
        yield connection
        connection.commit()
    except sqlite3.OperationalError as exc:
        # Roll back, then surface lock/busy gracefully; nothing is left dirty.
        try:
            connection.rollback()
        except Exception:
            pass
        if _is_locked_error(exc):
            raise DatabaseBusyError("Database is busy.") from exc
        raise
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


def _ensure_column(db, table, column, definition):
    """Add a column only when an older database does not already have it."""
    columns = {row[1] for row in db.execute("PRAGMA table_info(%s)" % table)}
    if column not in columns:
        db.execute("ALTER TABLE %s ADD COLUMN %s %s" % (table, column, definition))


def _has_marker(db, key):
    return db.execute(
        "SELECT 1 FROM schema_meta WHERE key = ? LIMIT 1", (key,)
    ).fetchone() is not None


def _set_marker(db, key, value=None):
    db.execute(
        "INSERT OR REPLACE INTO schema_meta (key, value) VALUES (?, ?)",
        (key, value or timestamp()),
    )


def initialize_database():
    """Create/upgrade the schema and migrate legacy rows exactly once."""
    with db_session() as db:
        db.execute("""
            CREATE TABLE IF NOT EXISTS attempts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                student TEXT NOT NULL,
                stage TEXT NOT NULL,
                score INTEGER NOT NULL,
                total INTEGER NOT NULL,
                weak_areas TEXT,
                category_scores TEXT,
                created_at TEXT NOT NULL
            )
        """)
        db.execute("""
            CREATE TABLE IF NOT EXISTS students (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL UNIQUE,
                created_at TEXT NOT NULL
            )
        """)
        # --- Google identity (additive). Existing rows keep name identity;
        # google_sub is unique and NULL for legacy rows. No existing table
        # or row is dropped or recreated.
        _ensure_column(db, "students", "google_sub", "TEXT")
        _ensure_column(db, "students", "google_email", "TEXT")
        _ensure_column(db, "students", "google_picture", "TEXT")
        _ensure_column(db, "students", "last_login", "TEXT")
        db.execute(
            "CREATE UNIQUE INDEX IF NOT EXISTS idx_students_google_sub ON students (google_sub)"
        )
        db.execute("""
            CREATE TABLE IF NOT EXISTS question_results (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                attempt_id INTEGER NOT NULL,
                student TEXT NOT NULL,
                stage TEXT NOT NULL,
                question_id TEXT NOT NULL,
                category TEXT NOT NULL,
                selected TEXT NOT NULL,
                correct_answer TEXT NOT NULL,
                is_correct INTEGER NOT NULL,
                created_at TEXT NOT NULL
            )
        """)
        db.execute("""
            CREATE TABLE IF NOT EXISTS concept_performance (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                attempt_id INTEGER NOT NULL,
                student TEXT NOT NULL,
                stage TEXT NOT NULL,
                concept TEXT NOT NULL,
                correct INTEGER NOT NULL,
                total INTEGER NOT NULL,
                percentage INTEGER NOT NULL,
                is_weak INTEGER NOT NULL,
                created_at TEXT NOT NULL
            )
        """)
        db.execute("""
            CREATE TABLE IF NOT EXISTS practice_assignments (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                student TEXT NOT NULL,
                weak_areas TEXT NOT NULL,
                question_ids TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
        """)
        db.execute("""
            CREATE TABLE IF NOT EXISTS schema_meta (
                key TEXT PRIMARY KEY,
                value TEXT NOT NULL
            )
        """)
        # --- Phase: learning-approach selection. Additive only; existing tables
        # and rows untouched. One row per (student, topic, assessment) so
        # navigating back / refreshing cannot create duplicate selections.
        db.execute("""
            CREATE TABLE IF NOT EXISTS learning_selections (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                student TEXT NOT NULL,
                topic TEXT NOT NULL DEFAULT 'recursion',
                approach TEXT NOT NULL,
                assessment_id TEXT,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL,
                UNIQUE(student, topic, assessment_id)
            )
        """)

        # --- Multi-topic migration: additive only. Existing rows default to
        # Recursion, so every pre-existing attempt stays exactly where it was.
        _ensure_column(db, "attempts", "topic", "TEXT NOT NULL DEFAULT 'recursion'")
        _ensure_column(db, "attempts", "answer_signature", "TEXT")
        _ensure_column(db, "question_results", "topic", "TEXT NOT NULL DEFAULT 'recursion'")
        _ensure_column(db, "concept_performance", "topic", "TEXT NOT NULL DEFAULT 'recursion'")
        _ensure_column(db, "practice_assignments", "topic", "TEXT NOT NULL DEFAULT 'recursion'")

        db.execute("""
            CREATE INDEX IF NOT EXISTS idx_attempts_student_topic
            ON attempts (student, topic, id)
        """)
        db.execute("""
            CREATE INDEX IF NOT EXISTS idx_question_results_student_topic
            ON question_results (student, topic, id)
        """)
        db.execute("""
            CREATE INDEX IF NOT EXISTS idx_concept_performance_student_topic
            ON concept_performance (student, topic, id)
        """)
        db.execute("""
            CREATE INDEX IF NOT EXISTS idx_practice_assignments_student_topic
            ON practice_assignments (student, topic, id)
        """)
        db.execute("""
            CREATE INDEX IF NOT EXISTS idx_attempts_signature
            ON attempts (student, topic, stage, answer_signature, created_at)
        """)
        # --- Learning-activity progress for Concept/Example approaches.
        # Additive only; existing tables/rows untouched. Idempotent per item.
        db.execute("""
            CREATE TABLE IF NOT EXISTS learning_progress (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                student TEXT NOT NULL,
                topic TEXT NOT NULL DEFAULT 'recursion',
                approach TEXT NOT NULL,
                assessment_id TEXT,
                concept TEXT,
                item_key TEXT,
                status TEXT NOT NULL DEFAULT 'completed',
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL,
                UNIQUE(student, topic, approach, item_key)
            )
        """)

        if not _has_marker(db, "legacy_backfilled"):
            names = [row[0] for row in db.execute("SELECT DISTINCT student FROM attempts")]
            for name in names:
                db.execute(
                    "INSERT OR IGNORE INTO students (name, created_at) VALUES (?, ?)",
                    (name, timestamp()),
                )

            for row in db.execute("SELECT * FROM attempts ORDER BY id"):
                attempt_id = row["id"]
                has_details = db.execute(
                    "SELECT 1 FROM concept_performance WHERE attempt_id = ? LIMIT 1", (attempt_id,)
                ).fetchone()
                if has_details:
                    continue
                try:
                    category_scores = json.loads(row["category_scores"] or "{}")
                    weak_areas = set(json.loads(row["weak_areas"] or "[]"))
                except (ValueError, TypeError):
                    category_scores, weak_areas = {}, set()
                for concept, values in category_scores.items():
                    total = int(values.get("total", 0))
                    correct = int(values.get("correct", 0))
                    percentage = round(correct / total * 100) if total else 0
                    db.execute("""
                        INSERT INTO concept_performance
                        (attempt_id, student, stage, concept, correct, total,
                         percentage, is_weak, created_at, topic)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """, (attempt_id, row["student"], row["stage"], concept, correct, total,
                          percentage, int(concept in weak_areas), row["created_at"],
                          row["topic"] or DEFAULT_TOPIC))
            _set_marker(db, "legacy_backfilled")

        if not _has_marker(db, "multi_topic_v1"):
            # The default clause already labelled legacy rows; this marker makes
            # the migration version explicit and idempotent on future starts.
            _set_marker(db, "multi_topic_v1")


def upsert_student(name):
    with db_session() as db:
        db.execute(
            "INSERT OR IGNORE INTO students (name, created_at) VALUES (?, ?)",
            (name, timestamp()),
        )


def fetch_student_by_name(name):
    with db_session() as db:
        row = db.execute("SELECT * FROM students WHERE name = ? LIMIT 1", (name,)).fetchone()
        return dict(row) if row else None


def fetch_student_by_google_sub(google_sub):
    with db_session() as db:
        row = db.execute(
            "SELECT * FROM students WHERE google_sub = ? LIMIT 1", (google_sub,)
        ).fetchone()
        return dict(row) if row else None


def _unique_student_name(db, base):
    """Return a display name based on ``base`` that is not already taken."""
    candidate = base
    suffix = 1
    while db.execute("SELECT 1 FROM students WHERE name = ?", (candidate,)).fetchone():
        suffix += 1
        candidate = "%s (%d)" % (base, suffix)
    return candidate


def upsert_google_student(google_sub, email=None, name=None, picture=None):
    """Find or create the student record for a verified Google identity.

    ``google_sub`` (Google subject) is the stable identity key. A Google
    sign-in either signs in to the existing record for that subject or
    creates a NEW student record. Existing name-based (legacy) records are
    never merged with a Google account by name or email, so historical
    records are never silently reassigned.
    """
    if not isinstance(google_sub, str) or not google_sub.strip():
        raise ValueError("google_sub must be a non-empty string.")
    google_sub = google_sub.strip()
    email = (email or "").strip() if isinstance(email, str) else ""
    name = (name or "").strip() if isinstance(name, str) else ""
    picture = (picture or "").strip() if isinstance(picture, str) else ""
    with db_session() as db:
        row = db.execute(
            "SELECT * FROM students WHERE google_sub = ? LIMIT 1", (google_sub,)
        ).fetchone()
        if row is not None:
            db.execute(
                """UPDATE students
                   SET google_email = COALESCE(?, google_email),
                       google_picture = COALESCE(?, google_picture),
                       last_login = ?
                   WHERE name = ?""",
                (email or None, picture or None, timestamp(), row["name"]),
            )
            return row["name"]
        base = name or email or "Google Student"
        candidate = _unique_student_name(db, base)
        now = timestamp()
        db.execute(
            """INSERT INTO students
               (name, created_at, google_sub, google_email, google_picture, last_login)
               VALUES (?, ?, ?, ?, ?, ?)""",
            (candidate, now, google_sub, email or None, picture or None, now),
        )
        return candidate


def touch_student_last_login(name):
    """Update the last_login timestamp for a student record."""
    with db_session() as db:
        db.execute(
            "UPDATE students SET last_login = ? WHERE name = ?",
            (timestamp(), name),
        )


def save_attempt(student, stage, score, total, weak_areas, category_scores,
                 explanations, topic=DEFAULT_TOPIC, answer_signature=None):
    """Persist an attempt and all derived detail rows in one transaction."""
    created_at = timestamp()
    with db_session() as db:
        db.execute(
            "INSERT OR IGNORE INTO students (name, created_at) VALUES (?, ?)",
            (student, created_at),
        )
        cursor = db.execute("""
            INSERT INTO attempts
            (student, stage, score, total, weak_areas, category_scores,
             created_at, topic, answer_signature)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (student, stage, score, total, json.dumps(weak_areas),
              json.dumps(category_scores), created_at, topic, answer_signature))
        attempt_id = cursor.lastrowid

        for item in explanations:
            db.execute("""
                INSERT INTO question_results
                (attempt_id, student, stage, question_id, category, selected,
                 correct_answer, is_correct, created_at, topic)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (attempt_id, student, stage, item["question_id"], item["category"],
                  item["selected"], item["correct_answer"], int(item["is_correct"]),
                  created_at, topic))

        for concept, values in category_scores.items():
            attempts_total = values["total"]
            percentage = round(values["correct"] / attempts_total * 100) if attempts_total else 0
            db.execute("""
                INSERT INTO concept_performance
                (attempt_id, student, stage, concept, correct, total, percentage,
                 is_weak, created_at, topic)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (attempt_id, student, stage, concept, values["correct"], attempts_total,
                  percentage, int(concept in weak_areas), created_at, topic))
    return attempt_id


def recent_duplicate(student, topic, stage, signature, window_seconds=120):
    """True when the exact answer set was submitted very recently."""
    if not signature:
        return False
    cutoff = (datetime.now() - timedelta(seconds=window_seconds)).strftime("%Y-%m-%d %H:%M:%S")
    with db_session() as db:
        row = db.execute("""
            SELECT 1 FROM attempts
            WHERE student = ? AND topic = ? AND stage = ?
              AND answer_signature = ? AND created_at >= ?
            LIMIT 1
        """, (student, topic, stage, signature, cutoff)).fetchone()
    return row is not None


def fetch_attempts(student, limit=50, topic=None):
    """Return attempts oldest-first with parsed fields and safe percentages."""
    with db_session() as db:
        if topic:
            rows = db.execute("""
                SELECT * FROM attempts WHERE student = ? AND topic = ?
                ORDER BY id DESC LIMIT ?
            """, (student, topic, limit)).fetchall()
        else:
            rows = db.execute("""
                SELECT * FROM attempts WHERE student = ? ORDER BY id DESC LIMIT ?
            """, (student, limit)).fetchall()

    attempts = []
    for row in reversed(rows):
        try:
            weak_areas = json.loads(row["weak_areas"] or "[]")
            category_scores = json.loads(row["category_scores"] or "{}")
        except (ValueError, TypeError):
            weak_areas, category_scores = [], {}
        total = row["total"] or 0
        attempts.append({
            "id": row["id"],
            "student": row["student"],
            "topic": row["topic"] or DEFAULT_TOPIC,
            "stage": row["stage"],
            "score": row["score"],
            "total": total,
            "percentage": round(row["score"] / total * 100) if total else 0,
            "weak_areas": weak_areas,
            "category_scores": category_scores,
            "created_at": row["created_at"],
        })
    return attempts


def fetch_latest_concept_accuracy(student, stage="diagnostic", topic=DEFAULT_TOPIC):
    """Latest per-concept accuracy for a stage and topic."""
    with db_session() as db:
        rows = db.execute("""
            SELECT concept, percentage FROM concept_performance
            WHERE student = ? AND stage = ? AND topic = ? AND total > 0 AND id IN (
                SELECT MAX(id) FROM concept_performance
                WHERE student = ? AND stage = ? AND topic = ? GROUP BY concept
            )
        """, (student, stage, topic, student, stage, topic)).fetchall()
    return {row["concept"]: row["percentage"] / 100 for row in rows}


def save_practice_assignment(student, weak_areas, question_ids, topic=DEFAULT_TOPIC):
    with db_session() as db:
        db.execute("""
            INSERT INTO practice_assignments (student, weak_areas, question_ids, created_at, topic)
            VALUES (?, ?, ?, ?, ?)
        """, (student, json.dumps(weak_areas), json.dumps(question_ids), timestamp(), topic))


def fetch_latest_assignment(student, topic=DEFAULT_TOPIC):
    with db_session() as db:
        row = db.execute("""
            SELECT * FROM practice_assignments WHERE student = ? AND topic = ?
            ORDER BY id DESC LIMIT 1
        """, (student, topic)).fetchone()
    if not row:
        return None
    try:
        question_ids = json.loads(row["question_ids"] or "[]")
        weak_areas = json.loads(row["weak_areas"] or "[]")
    except (ValueError, TypeError):
        return None
    return {
        "question_ids": question_ids,
        "weak_areas": weak_areas,
        "topic": row["topic"] or DEFAULT_TOPIC,
        "created_at": row["created_at"],
    }


def fetch_question_results(student, limit=50, attempt_id=None, topic=None):
    """Return question-level results, optionally scoped to attempt and topic."""
    columns = ("SELECT question_id, category, selected, correct_answer, "
               "is_correct, stage, created_at, topic FROM question_results ")
    params = [student]
    where = "WHERE student = ?"
    if attempt_id is not None:
        where += " AND attempt_id = ?"
        params.append(attempt_id)
    if topic:
        where += " AND topic = ?"
        params.append(topic)
    sql = columns + where + " ORDER BY id DESC LIMIT ?"
    params.append(limit)
    with db_session() as db:
        rows = db.execute(sql, params).fetchall()
    return [dict(row) for row in rows]


def fetch_students():
    with db_session() as db:
        rows = db.execute("SELECT name, created_at FROM students ORDER BY id").fetchall()
    return [dict(row) for row in rows]


def save_learning_selection(student, topic, approach, assessment_id=None):
    """Persist the chosen learning approach for a learner+topic+assessment.

    Idempotent: INSERT OR REPLACE keyed by UNIQUE(student, topic, assessment_id),
    so navigating backward or refreshing does not create duplicate records.
    Does not touch any existing table. Approach validity is enforced by caller.
    """
    topic = topic or DEFAULT_TOPIC
    aid = assessment_id or ""
    now = timestamp()
    with db_session() as db:
        db.execute(
            """INSERT OR REPLACE INTO learning_selections
               (student, topic, approach, assessment_id, created_at, updated_at)
               VALUES (?, ?, ?, ?, COALESCE(
                   (SELECT created_at FROM learning_selections
                    WHERE student=? AND topic=? AND assessment_id=?), ?), ?)""",
            (student, topic, approach, aid, student, topic, aid, now, now),
        )
    return fetch_latest_selection(student, topic, assessment_id=aid)


def fetch_latest_selection(student, topic=DEFAULT_TOPIC, assessment_id=None):
    topic = topic or DEFAULT_TOPIC
    with db_session() as db:
        if assessment_id is not None:
            row = db.execute(
                """SELECT * FROM learning_selections
                   WHERE student=? AND topic=? AND assessment_id=?
                   ORDER BY id DESC LIMIT 1""",
                (student, topic, assessment_id or ""),
            ).fetchone()
        else:
            row = db.execute(
                """SELECT * FROM learning_selections
                   WHERE student=? AND topic=?
                   ORDER BY id DESC LIMIT 1""",
                (student, topic),
            ).fetchone()
    return dict(row) if row else None


def fetch_learning_selections(student, topic=None):
    with db_session() as db:
        if topic:
            rows = db.execute(
                "SELECT * FROM learning_selections WHERE student=? AND topic=? ORDER BY id",
                (student, topic)).fetchall()
        else:
            rows = db.execute(
                "SELECT * FROM learning_selections WHERE student=? ORDER BY id", (student,)).fetchall()
    return [dict(r) for r in rows]


def save_learning_progress(student, topic, approach, concept=None, item_key=None, status="completed", assessment_id=None):
    """Idempotent learning-activity progress. Additive table only.

    One row per (student,topic,approach,item_key); INSERT OR REPLACE so refresh/
    repeated clicks don't duplicate. Existing tables untouched. No scoring change.
    """
    with db_session() as db:
        db.execute(
            """INSERT OR REPLACE INTO learning_progress
               (student, topic, approach, assessment_id, concept, item_key, status, created_at, updated_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, COALESCE(
                   (SELECT created_at FROM learning_progress
                    WHERE student=? AND topic=? AND approach=? AND item_key=?), ?), ?)""",
            (student, topic or DEFAULT_TOPIC, approach, assessment_id or "", concept or "",
             item_key or "", status, student, topic or DEFAULT_TOPIC, approach, item_key or "",
             timestamp(), timestamp()),
        )
    return fetch_learning_progress(student, topic, approach)


def fetch_learning_progress(student, topic=DEFAULT_TOPIC, approach=None):
    topic = topic or DEFAULT_TOPIC
    with db_session() as db:
        if approach:
            rows = db.execute(
                """SELECT * FROM learning_progress
                   WHERE student=? AND topic=? AND approach=? ORDER BY id""",
                (student, topic, approach)).fetchall()
        else:
            rows = db.execute(
                "SELECT * FROM learning_progress WHERE student=? AND topic=? ORDER BY id",
                (student, topic)).fetchall()
    return [dict(r) for r in rows]
