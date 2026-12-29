"""COGNITARA - Multi-topic Adaptive Learning Intervention System (Flask app).

The adaptive behaviour is rule-based and fully explainable. See engine.py for
the rules and topic registry, and db.py for SQLite persistence.

--------------------------------------------------------------------------------
Phase 1 security & session-isolation notes
--------------------------------------------------------------------------------
A. Flask session secret
   * The insecure hardcoded fallback secret has been removed.
   * ``COGNITARA_SECRET_KEY`` is still honoured. A non-empty value is required
     for non-development execution; a clear startup error is raised otherwise.
   * For local development only, a *safe* configuration path is provided:
       - development mode (``COGNITARA_ENV=development`` or ``COGNITARA_DEBUG=1``
         or explicit test mode), AND no ``COGNITARA_SECRET_KEY`` ->
       a randomly generated secret is created **once** and persisted to a
       git-ignored local file (``.cognitara_dev_secret``); it is reused on later
       starts so existing sessions are not silently invalidated. The value is
       never printed or logged.
   * A fresh secret is NEVER generated on every startup in non-development.
   * Nothing ever prints or logs the actual secret value.

B. Debug mode
   * Debug mode is OFF by default.
   * ``COGNITARA_DEBUG`` is preserved as the interface; debug is enabled ONLY
     through explicit development configuration (``COGNITARA_DEBUG=1`` truthy)
     AND not in production mode. Production can never accidentally enable the
     Flask debugger. The insecure Werkzeug debugger PIN is never exposed.

C. Student / session isolation
   * Student identity is taken from the server-side Flask session.
   * A request-supplied ``student`` name/identifier can NEVER override the
     session identity and can NEVER select another student's data once a session
     identity exists (session wins).
   * A backward-compatible fallback uses a request-supplied name ONLY when there
     is no session identity at all (documented prototype limitation; see
     README "Phase 1 security"). ``/api/student`` POST remains the onboarding
     entry that establishes session identity.
   * Consistent identity handling across /api/student, /api/quiz, /api/check,
     /api/submit, /api/progress, /api/analysis, /api/history (and /api/topics).
   * No full authentication system is introduced (college prototype); remaining
     limitations are documented in README.

D. Practice assignment validation
   * ``/api/check`` and ``/api/submit`` use consistent assignment validation.
   * The database is authoritative; session-only assignment data is not trusted
     for an identified student. Arbitrary/expired practice questions are
     rejected. Valid existing practice workflows and immediate educational
     feedback are preserved.

E. CSRF protection
   * Session-bound synchronous CSRF token; ``X-CSRF-Token`` header (or form /
     JSON ``csrf_token`` field). State-changing routes require a valid token.
   * Token is issued by ``GET /api/csrf-token`` and on session creation.
   * Vanilla-JS compatible; no new dependency. ``CSRF_ENABLED`` config exists.
   * Missing/invalid/expired tokens are rejected with a clear 403.

F. Input validation & request limits
   * JSON is parsed safely; malformed JSON, wrong types, unexpected oversized
     inputs are rejected with consistent HTTP errors; no tracebacks/DB details
     leak to clients. ``MAX_CONTENT_LENGTH`` caps request size.

G. SQLite concurrency
   * Connections use a busy timeout; lock/busy errors are handled gracefully
     (HTTP 503). See db.py.

H. Practice answer feedback
   * Diagnostic answer keys stay protected (public_question strips them).
   * Immediate practice feedback (incl. correct answer + explanation) is kept.
   * Distinction between educational feedback and secure examination is
     documented in README.
--------------------------------------------------------------------------------
"""

from __future__ import annotations

import hashlib
import hmac
import json
import os
import secrets
import sys
import time

from flask import Flask, jsonify, render_template, request, session
from werkzeug.exceptions import HTTPException

import db
import engine
import google_auth

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

CSRF_SESSION_KEY = "csrf_token"
CSRF_HEADER = "X-CSRF-Token"
CSRF_FIELD = "csrf_token"
CSRF_SAFE_METHODS = {"GET", "HEAD", "OPTIONS", "TRACE"}

# Limits (proportionate for a college prototype).
MAX_CONTENT_LENGTH = int(os.environ.get("COGNITARA_MAX_CONTENT_LENGTH", str(1 * 1024 * 1024)))
MAX_NAME_LENGTH = 200
MAX_ANSWERS = 500

# Opt-in cross-origin support for an approved hosted front-end (e.g. Lovable).
# Empty allowlist (default) keeps the existing same-origin-only behaviour and
# emits no Access-Control-* headers at all. Only exact origins are ever echoed
# back (never "*"), and credentials are allowed only for those origins.
CORS_ALLOWED_ORIGINS = tuple(
    origin.strip().rstrip("/")
    for origin in os.environ.get("COGNITARA_ALLOWED_ORIGINS", "").split(",")
    if origin.strip()
)
# Cross-site cookies (SameSite=None) are required for a genuinely cross-origin
# front-end. They only take effect in production and always with Secure=True.
CROSS_SITE_COOKIES = (
    os.environ.get("COGNITARA_CROSS_SITE_COOKIES", "").strip().lower()
    in ("1", "true", "yes", "on")
)

DEV_SECRET_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".cognitara_dev_secret")

app = Flask(
    __name__,
    template_folder="templates",
    static_folder="templates/static",
    static_url_path="/static",
)

# ---------------------------------------------------------------------------
# Environment / configuration helpers (never expose secret values)
# ---------------------------------------------------------------------------

def _env_flag(name: str, default: bool = False) -> bool:
    raw = os.environ.get(name)
    if raw is None:
        return default
    return raw.strip().lower() in ("1", "true", "yes", "on", "development", "dev")


def _env(name: str, default: str = "") -> str:
    return (os.environ.get(name) or default).strip()


def _is_testing() -> bool:
    return bool(app.testing) or _env_flag("COGNITARA_TESTING") or "unittest" in sys.modules


def _is_production() -> bool:
    env = _env("COGNITARA_ENV").lower() or _env("FLASK_ENV").lower()
    if env in ("production", "prod"):
        return True
    if env in ("development", "dev", "test", "testing"):
        return False
    # No explicit environment. Treat debug+dev as development; otherwise production-safe.
    return not _is_development()


def _is_development() -> bool:
    env = _env("COGNITARA_ENV").lower() or _env("FLASK_ENV").lower()
    if env in ("production", "prod"):
        return False
    if env in ("development", "dev", "test", "testing"):
        return True
    if _is_testing():
        return True
    return _debug_requested()


def _debug_requested() -> bool:
    """Debug is OFF unless explicitly requested for development AND not production."""
    if _env("COGNITARA_ENV").lower() in ("production", "prod"):
        return False
    if _env("FLASK_ENV").lower() in ("production", "prod"):
        return False
    # Explicit development flag required. Default OFF.
    return _env_flag("COGNITARA_DEBUG", default=False)


def _explicit_secret() -> str:
    return _env("COGNITARA_SECRET_KEY")


def _generated_dev_secret() -> str:
    """Generate-once + persist a development secret; never logged.

    Used ONLY in development when no explicit secret is configured. The file is
    git-ignored. Not used for non-development execution.
    """
    # Test runs: ephemeral random key, never printed, never persisted.
    if _is_testing():
        return secrets.token_hex(32)
    try:
        if os.path.exists(DEV_SECRET_FILE):
            with open(DEV_SECRET_FILE, "r", encoding="utf-8") as handle:
                existing = handle.read().strip()
            if existing:
                return existing
        value = secrets.token_hex(32)
        with open(DEV_SECRET_FILE, "w", encoding="utf-8") as handle:
            handle.write(value)
        try:
            os.chmod(DEV_SECRET_FILE, 0o600)
        except OSError:
            pass
        # Note: deliberately does NOT print the secret value.
        print("COGNITARA: created a local development session secret at "
              + os.path.basename(DEV_SECRET_FILE)
              + " (git-ignored, not printed). Set COGNITARA_SECRET_KEY for shared/production use.",
              file=sys.stderr)
        return value
    except OSError:
        # If we cannot persist, fall back to a process-lifetime random secret.
        # (Only in development; never hardcoded; never printed.)
        return secrets.token_hex(32)


def _resolve_secret_key() -> str:
    explicit = _explicit_secret()
    if explicit:
        return explicit
    if _is_development():
        return _generated_dev_secret()
    # Non-development without an explicit secret: clear startup error.
    raise RuntimeError(
        "COGNITARA_SECRET_KEY is required for non-development execution. "
        "Set a strong, randomly generated secret in the environment "
        "(see README 'Phase 1 security'). Refusing to start with an insecure "
        "or missing session secret. The secret value is never printed or logged."
    )


def enforce_secret_configuration() -> None:
    """Clear startup error when non-development configuration is missing.

    Safe to call at startup; never prints or logs the secret value.
    """
    if _is_development():
        return
    if not _explicit_secret():
        raise RuntimeError(
            "COGNITARA_SECRET_KEY is required for non-development execution. "
            "Set a strong, randomly generated secret. Refusing to start. "
            "(Secret value is never printed or logged.)"
        )


# ---------------------------------------------------------------------------
# Secret + session cookie configuration
# ---------------------------------------------------------------------------

app.secret_key = _resolve_secret_key()

# SameSite=Lax is the safe default (same-origin front-end / proxy). Only an
# explicitly configured production deployment that talks to an approved
# cross-origin front-end may request SameSite=None; Secure is then enforced.
_SESSION_SAMESITE = (
    "None"
    if (CROSS_SITE_COOKIES and _is_production() and not _is_testing())
    else "Lax"
)

app.config.update(
    MAX_CONTENT_LENGTH=MAX_CONTENT_LENGTH,
    MAX_FORM_MEMORY_SIZE=MAX_CONTENT_LENGTH,
    MAX_FORM_PARTS=1000,
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE=_SESSION_SAMESITE,
    SESSION_COOKIE_SECURE=_is_production() and not _is_testing(),
    CSRF_ENABLED=True,
    CSRF_FORCE_IN_TESTS=False,
    # Never silently start with debug in production.
    DEBUG=_debug_requested(),
    PROPAGATE_EXCEPTIONS=False,
)

DB_PATH = db.DB_PATH
CATEGORY_NAMES = engine.CATEGORY_NAMES
RECOMMENDATIONS = engine.CONCEPTS
DIAGNOSTIC_QUESTIONS = engine.DIAGNOSTIC_QUESTIONS
PRACTICE_QUESTIONS = engine.PRACTICE_QUESTIONS

# Re-exported for compatibility with any code that imported these from app.py.
get_db = db.get_db
initialize_database = db.initialize_database
public_question = engine.public_question


# ---------------------------------------------------------------------------
# CSRF helpers
# ---------------------------------------------------------------------------

def _csrf_protection_enabled() -> bool:
    if not app.config.get("CSRF_ENABLED", True):
        return False
    if app.testing:
        return bool(app.config.get("CSRF_FORCE_IN_TESTS")) or False
    if app.config.get("CSRF_FORCE_IN_TESTS"):
        return True
    if _is_testing():
        return bool(app.config.get("CSRF_FORCE_IN_TESTS"))
    return True


def _csrf_token() -> str:
    token = session.get(CSRF_SESSION_KEY)
    if not token:
        token = secrets.token_hex(32)
        session[CSRF_SESSION_KEY] = token
    return token


def _request_csrf_token() -> str:
    token = request.headers.get(CSRF_HEADER, "")
    if token:
        return token.strip()
    if request.form and request.form.get(CSRF_FIELD):
        return str(request.form.get(CSRF_FIELD)).strip()
    # JSON body token (silent; never raises on malformed JSON here).
    try:
        data = request.get_json(silent=True)
    except Exception:
        data = None
    if isinstance(data, dict) and data.get(CSRF_FIELD):
        return str(data.get(CSRF_FIELD)).strip()
    return ""


def _csrf_valid() -> bool:
    if request.method in CSRF_SAFE_METHODS:
        return True
    if not _csrf_protection_enabled():
        return True
    session_token = session.get(CSRF_SESSION_KEY, "")
    provided = _request_csrf_token()
    if not session_token or not provided:
        return False
    return hmac.compare_digest(str(session_token), str(provided))


@app.before_request
def _csrf_protect():
    """Reject state-changing requests with missing/invalid CSRF tokens."""
    if request.method in CSRF_SAFE_METHODS:
        return None
    if not _csrf_protection_enabled():
        return None
    if not _csrf_valid():
        return jsonify({
            "error": "CSRF token missing or invalid.",
            "csrf": "Reload and retry with a valid X-CSRF-Token.",
        }), 403
    return None


@app.after_request
def _apply_response_security_headers(response):
    """Strict, opt-in CORS plus baseline production security headers.

    * CORS: only an exact origin listed in COGNITARA_ALLOWED_ORIGINS is echoed
      back (never a wildcard), with credentials enabled for it. When the
      allowlist is empty nothing is added, so the current same-origin
      behaviour and responses are unchanged.
    * Security headers are added only in real production runs (never in tests
      or local development), so they cannot affect existing behaviour.
    """
    origin = (request.headers.get("Origin") or "").rstrip("/")
    if origin and origin in CORS_ALLOWED_ORIGINS:
        response.headers["Access-Control-Allow-Origin"] = origin
        response.headers["Access-Control-Allow-Credentials"] = "true"
        response.headers["Access-Control-Allow-Headers"] = "Content-Type, X-CSRF-Token, Accept"
        response.headers["Access-Control-Allow-Methods"] = "GET, POST, DELETE, OPTIONS"
        response.headers["Access-Control-Max-Age"] = "600"
        response.vary.add("Origin")

    if _is_production() and not _is_testing():
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("Referrer-Policy", "same-origin")
        response.headers.setdefault("X-Frame-Options", "SAMEORIGIN")

    return response


# ---------------------------------------------------------------------------
# Student identity (session-based; request values cannot override session)
# ---------------------------------------------------------------------------

def _requested_student() -> str:
    """Request-supplied student name (backward compat), NOT trusted over session."""
    value = None
    if request.method in ("POST", "PUT", "PATCH", "DELETE"):
        try:
            data = request.get_json(silent=True)
        except Exception:
            data = None
        if isinstance(data, dict) and "student" in data:
            value = data.get("student")
    if value is None:
        value = request.args.get("student", "")
    return engine.normalise_student(value)


def _current_student():
    """Session-based identity. Session always wins; cannot pick another student."""
    session_student = engine.normalise_student(session.get("student", ""))
    if session_student:
        return session_student
    # No session identity yet: backward-compatible fallback. This cannot read
    # or modify a *different* session's student because identity is keyed to
    # this browser session once established. See README limitations.
    return _requested_student()


def _resolve_topic(data=None):
    """Resolve a topic from JSON, query string or session; Recursion by default."""
    raw = None
    if data and "topic" in data:
        raw = data.get("topic")
    elif request.args.get("topic"):
        raw = request.args.get("topic")
    elif session.get("topic"):
        raw = session.get("topic")
    if raw is None:
        return engine.DEFAULT_TOPIC
    topic = str(raw).strip().lower()
    if not engine.valid_topic(topic):
        raise engine.ValidationError("Invalid topic. Choose a supported topic.")
    return topic


def _parse_weak_argument(raw, topic):
    if not raw:
        return []
    concepts = engine.topic_concepts(topic)
    return [item.strip() for item in str(raw).split(",") if item.strip() in concepts]


def _accuracy_from_result(result):
    accuracy = {}
    for concept, values in result["category_scores"].items():
        if values["total"]:
            accuracy[concept] = values["correct"] / values["total"]
    return accuracy


def _answer_signature(answers, topic, stage):
    pairs = []
    for item in answers or []:
        if isinstance(item, dict):
            pairs.append((str(item.get("id", "")), str(item.get("answer", "")).strip().upper()))
    payload = topic + "|" + stage + "|" + json.dumps(sorted(pairs), separators=(",", ":"))
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def _store_session_assignment(topic, question_ids):
    assignments = dict(session.get("practice_assignments") or {})
    assignments[topic] = [str(qid) for qid in question_ids]
    session["practice_assignments"] = assignments
    session["practice_topic"] = topic
    # Kept for older clients and the original single-topic workflow.
    session["practice_question_ids"] = assignments[topic]


def _allowed_practice_ids(student, topic):
    """Database-backed assignment validation. DB is authoritative.

    Session-only assignment data is NOT trusted for an identified student.
    Question IDs are always validated against the server question bank.
    """
    if student:
        assignment = db.fetch_latest_assignment(student, topic)
        if assignment and assignment["question_ids"]:
            return [str(qid) for qid in assignment["question_ids"]]
        # Identified student with no DB assignment -> not allowed. Do not trust session.
        return []
    # Unauthenticated prototype session (no student named): session-only practice
    # set. It cannot affect any other student. Question IDs are still validated
    # against the server question bank downstream. (Documented limitation.)
    assignments = dict(session.get("practice_assignments") or {})
    ids = assignments.get(topic) or []
    if session.get("practice_topic") == topic and ids:
        return [str(qid) for qid in ids]
    return []


# ---------------------------------------------------------------------------
# Input validation
# ---------------------------------------------------------------------------

def _json_body():
    """Return a JSON object body or raise a 400-style ValidationError.

    Rejects malformed JSON, non-object JSON, and oversized payloads safely.
    Never leaks tracebacks or database details.
    """
    if not request.is_json:
        raise engine.ValidationError("Content-Type must be application/json.")
    try:
        data = request.get_json(silent=False)
    except HTTPException:
        # e.g. RequestEntityTooLarge (413) from MAX_CONTENT_LENGTH; re-raise.
        raise
    except Exception:
        raise engine.ValidationError("Malformed JSON body.")
    if data is None:
        raise engine.ValidationError("Malformed or empty JSON body.")
    if not isinstance(data, dict):
        raise engine.ValidationError("JSON body must be an object.")
    return data


def _check_unknown_fields(data, allowed):
    unknown = [k for k in data.keys() if k not in allowed]
    if unknown:
        raise engine.ValidationError("Unexpected field(s): " + ", ".join(str(k)[:40] for k in unknown[:5]))


def _clean_student(value):
    if value is not None and not isinstance(value, str):
        raise engine.ValidationError("Student name must be a string.")
    name = engine.normalise_student(value or "")
    if not name:
        raise engine.ValidationError("Please enter your name.")
    if len(name) > MAX_NAME_LENGTH:
        raise engine.ValidationError("Student name is too long.")
    return name


# ---------------------------------------------------------------------------
# Routes
# ---------------------------------------------------------------------------

@app.route("/")
def home():
    return render_template("index.html")


@app.route("/api/health")
def health():
    return jsonify({
        "status": "running",
        "project": "COGNITARA",
        "engine": "rule-based",
        "claims_ai": False,
        "database": os.path.basename(db.DB_PATH),
        "topics": len(engine.list_topics()),
        "message": "Backend connected",
    })


@app.route("/api/csrf-token")
def csrf_token():
    """Issue the session CSRF token for the vanilla-JS frontend."""
    return jsonify({"csrf_token": _csrf_token()})


@app.route("/api/topics")
def topics():
    student = _current_student()
    attempts = db.fetch_attempts(student) if student else []
    summaries = {item["topic"]: item for item in engine.topic_summaries(attempts)}
    items = []
    for info in engine.list_topics():
        summary = summaries.get(info["key"], {})
        items.append({
            "key": info["key"],
            "name": info["name"],
            "description": info["description"],
            "icon": info["icon"],
            "concept_count": len(info["concepts"]),
            "concepts": {key: value["name"] for key, value in info["concepts"].items()},
            "diagnostic_questions": len(info["diagnostic_questions"]),
            "practice_questions": len(info["practice_questions"]),
            "attempt_count": summary.get("attempt_count", 0),
            "latest_percentage": summary.get("latest_percentage"),
            "comparison": summary.get("comparison"),
        })
    return jsonify({
        "default_topic": engine.DEFAULT_TOPIC,
        "threshold": engine.PROFICIENCY_THRESHOLD,
        "topics": items,
    })


@app.route("/api/concepts")
def concepts():
    try:
        topic = _resolve_topic()
    except engine.ValidationError as exc:
        return jsonify({"error": str(exc)}), 400
    items = []
    for key, content in engine.topic_concepts(topic).items():
        items.append({
            "key": key,
            "name": content["name"],
            "short": content["short"],
            "summary": content["summary"],
            "explanation": content["explanation"],
            "example": content["example_text"],
            "example_code": content["example_code"],
            "key_terms": content["key_terms"],
            "checklist": content["checklist"],
            "practice": content["practice"],
            "diagnostic_questions": sum(
                1 for q in engine.question_bank("diagnostic", topic) if q["category"] == key
            ),
            "practice_questions": sum(
                1 for q in engine.question_bank("practice", topic) if q["category"] == key
            ),
        })
    return jsonify({
        "topic": topic,
        "topic_name": engine.topic_name(topic),
        "threshold": engine.PROFICIENCY_THRESHOLD,
        "concepts": items,
    })


@app.route("/api/student", methods=["GET", "POST", "DELETE"])
def student_identity():
    """Session-based student identity. Identity always comes from the session."""
    if request.method == "DELETE":
        for key in ("student", "practice_weak", "practice_question_ids",
                    "practice_assignments", "practice_topic"):
            session.pop(key, None)
        # Rotate CSRF token on identity change.
        session[CSRF_SESSION_KEY] = secrets.token_hex(32)
        return jsonify({"student": "", "cleared": True, "csrf_token": session[CSRF_SESSION_KEY]})

    if request.method == "POST":
        try:
            data = _json_body()
            _check_unknown_fields(data, {"student", CSRF_FIELD})
            name = _clean_student(data.get("student", ""))
        except engine.ValidationError as exc:
            return jsonify({"error": str(exc)}), 400
        # Onboarding establishes THIS session's identity. Session is authoritative.
        session["student"] = name
        # Rotate CSRF token on identity change to prevent session fixation abuse.
        session[CSRF_SESSION_KEY] = secrets.token_hex(32)
        db.upsert_student(name)
        return jsonify({"student": name, "saved": True, "csrf_token": session[CSRF_SESSION_KEY]})

    return jsonify({"student": engine.normalise_student(session.get("student", ""))})


@app.route("/api/quiz")
def get_quiz():
    stage = request.args.get("stage", "diagnostic")
    if stage not in ("diagnostic", "practice"):
        return jsonify({"error": "Invalid quiz stage."}), 400
    try:
        topic = _resolve_topic()
    except engine.ValidationError as exc:
        return jsonify({"error": str(exc)}), 400
    session["topic"] = topic

    if stage == "diagnostic":
        return jsonify({
            "stage": stage,
            "topic": topic,
            "topic_name": engine.topic_name(topic),
            "questions": [engine.public_question(q, topic=topic)
                          for q in engine.question_bank("diagnostic", topic)],
            "adaptive_basis": {
                "rule": "Fixed diagnostic covers every concept in %s." % engine.topic_name(topic),
            },
        })

    student = _current_student()
    assignment = db.fetch_latest_assignment(student, topic) if student else None
    requested_weak = _parse_weak_argument(request.args.get("weak", ""), topic)

    if assignment and (not requested_weak or set(requested_weak) == set(assignment["weak_areas"])):
        weak_areas = assignment["weak_areas"]
        question_ids = assignment["question_ids"]
        lookup = {q["id"]: q for q in engine.question_bank("practice", topic)}
        questions = [engine.public_question(lookup[qid], "Assigned practice set", topic=topic)
                     for qid in question_ids if qid in lookup]
        rule = "Reusing the practice set assigned after your last %s assessment." % engine.topic_name(topic)
    else:
        weak_areas = requested_weak
        accuracy = db.fetch_latest_concept_accuracy(student, "diagnostic", topic) if student else {}
        selected = engine.select_practice_questions(weak_areas, accuracy, topic=topic)
        questions = selected
        question_ids = [q["id"] for q in selected]
        if student:
            db.save_practice_assignment(student, weak_areas, question_ids, topic)
        rule = (
            "Weak concepts below 70% get up to two practice questions each; "
            "starting difficulty depends on the concept accuracy."
            if weak_areas else
            "No weak concepts detected, so an easier mixed review set was selected."
        )

    session["practice_weak"] = weak_areas
    _store_session_assignment(topic, question_ids)
    return jsonify({
        "stage": stage,
        "topic": topic,
        "topic_name": engine.topic_name(topic),
        "questions": questions,
        "weak_areas": weak_areas,
        "adaptive_basis": {
            "rule": rule,
            "threshold": engine.PROFICIENCY_THRESHOLD,
            "question_ids": question_ids,
        },
    })


@app.route("/api/check", methods=["POST"])
def check_answer():
    """Give feedback for the current, DB-validated practice set only."""
    try:
        data = _json_body()
        _check_unknown_fields(data, {"stage", "topic", "id", "answer", CSRF_FIELD})
    except engine.ValidationError as exc:
        return jsonify({"error": str(exc)}), 400

    stage = str(data.get("stage", "")).strip().lower()
    if stage != "practice":
        return jsonify({"error": "Immediate feedback is available for adaptive practice only."}), 400
    try:
        topic = _resolve_topic(data)
    except engine.ValidationError as exc:
        return jsonify({"error": str(exc)}), 400

    # Answer/id types validated by engine; reject non-strings early.
    if "id" in data and not isinstance(data.get("id"), str):
        return jsonify({"error": "Question id must be a string."}), 400
    if "answer" in data and not isinstance(data.get("answer"), str):
        return jsonify({"error": "Answer must be a string."}), 400

    student = _current_student()
    allowed = {str(qid) for qid in _allowed_practice_ids(student, topic)}
    if not allowed:
        return jsonify({"error": "Start adaptive practice for this topic first."}), 400

    try:
        result = engine.check_answer(stage, data.get("id", ""), data.get("answer", ""), topic)
    except engine.ValidationError as exc:
        return jsonify({"error": str(exc)}), 400

    if result["question_id"] not in allowed:
        return jsonify({"error": "This question is not in your current practice set."}), 400
    result["topic"] = topic
    return jsonify(result)


@app.route("/api/submit", methods=["POST"])
def submit_quiz():
    try:
        data = _json_body()
        _check_unknown_fields(data, {"student", "stage", "topic", "answers", CSRF_FIELD})
    except engine.ValidationError as exc:
        return jsonify({"error": str(exc)}), 400

    # --- session-based identity; request cannot pick another student ---
    session_student = engine.normalise_student(session.get("student", ""))
    try:
        requested_student = _clean_student(data.get("student", "")) if not session_student else ""
    except engine.ValidationError as exc:
        return jsonify({"error": str(exc)}), 400

    if session_student:
        student = session_student  # session wins; cannot modify another student
    else:
        student = requested_student
    if not student:
        return jsonify({"error": "Please enter your name."}), 400

    stage = data.get("stage", "")
    if not isinstance(stage, str) or stage not in ("diagnostic", "practice"):
        return jsonify({"error": "Invalid assessment stage."}), 400
    try:
        topic = _resolve_topic(data)
    except engine.ValidationError as exc:
        return jsonify({"error": str(exc)}), 400

    answers = data.get("answers", [])
    if not isinstance(answers, list):
        return jsonify({"error": "Answers must be a list."}), 400
    if len(answers) > MAX_ANSWERS:
        return jsonify({"error": "Too many answers."}), 400

    session["student"] = student
    session["topic"] = topic

    signature = _answer_signature(answers, topic, stage)
    if db.recent_duplicate(student, topic, stage, signature):
        return jsonify({"error": "This exact answer set was already submitted recently."}), 409

    expected_ids = None
    if stage == "practice":
        # Database-backed assignment validation; session-only data not trusted.
        assignment = db.fetch_latest_assignment(student, topic)
        if not assignment or not assignment["question_ids"]:
            return jsonify({"error": "Start adaptive practice for this topic first so questions can be assigned."}), 400
        expected_ids = assignment["question_ids"]

    try:
        result = engine.evaluate_answers(answers, stage, expected_ids, topic)
    except engine.ValidationError as exc:
        return jsonify({"error": str(exc)}), 400

    weak_areas = engine.identify_weak_concepts(result["category_scores"])
    recommendations = engine.build_recommendations(weak_areas, topic)
    attempt_id = db.save_attempt(
        student, stage, result["score"], result["total"], weak_areas,
        result["category_scores"], result["explanations"], topic, signature,
    )

    payload = dict(result)
    payload.update({
        "attempt_id": attempt_id,
        "student": student,
        "topic": topic,
        "topic_name": engine.topic_name(topic),
        "weak_areas": weak_areas,
        "weak_area_names": [engine.topic_concepts(topic)[c]["name"] for c in weak_areas],
        "recommendations": recommendations,
    })

    if stage == "diagnostic":
        accuracy = _accuracy_from_result(result)
        selected = engine.select_practice_questions(weak_areas, accuracy, topic=topic)
        question_ids = [q["id"] for q in selected]
        db.save_practice_assignment(student, weak_areas, question_ids, topic)
        _store_session_assignment(topic, question_ids)
        payload["next_step"] = {
            "ready": True,
            "question_count": len(question_ids),
            "message": "Adaptive practice has been prepared from your weak concepts.",
        }
    else:
        # Subsequent practice is adjusted using the answers just submitted.
        practice_accuracy = _accuracy_from_result(result)
        follow_up = engine.select_practice_questions(weak_areas, practice_accuracy, topic=topic)
        follow_up_ids = [q["id"] for q in follow_up]
        db.save_practice_assignment(student, weak_areas, follow_up_ids, topic)
        _store_session_assignment(topic, follow_up_ids)
        topic_attempts = db.fetch_attempts(student, topic=topic)
        payload["progress"] = engine.calculate_progress(topic_attempts, topic)
        payload["follow_up"] = {
            "question_count": len(follow_up_ids),
            "weak_areas": weak_areas,
            "message": (
                "Your next practice set is adjusted from these answers."
                if weak_areas else
                "No weak concepts remain; your next set is a mixed review."
            ),
        }

    return jsonify(payload)


@app.route("/api/progress")
def progress():
    student = _current_student()
    try:
        topic = _resolve_topic()
    except engine.ValidationError as exc:
        return jsonify({"error": str(exc)}), 400
    if not student:
        return jsonify({
            "student": "", "topic": topic, "topic_name": engine.topic_name(topic),
            "attempts": [], "comparison": None, "concepts": [],
            "topics": [],
            "counts": {"attempt_count": 0, "diagnostic_count": 0, "practice_count": 0},
        })

    all_attempts = db.fetch_attempts(student)
    topic_attempts = [a for a in all_attempts if a.get("topic", engine.DEFAULT_TOPIC) == topic]
    summary = engine.calculate_progress(topic_attempts, topic)
    return jsonify({
        "student": student,
        "topic": topic,
        "topic_name": engine.topic_name(topic),
        "attempts": topic_attempts,
        "comparison": summary["comparison"],
        "concepts": summary["concepts"],
        "topics": engine.topic_summaries(all_attempts),
        "counts": {
            "attempt_count": summary["attempt_count"],
            "diagnostic_count": summary["diagnostic_count"],
            "practice_count": summary["practice_count"],
        },
    })


@app.route("/api/history")
def history():
    student = _current_student()
    if not student:
        return jsonify({"student": "", "question_results": []})
    topic_arg = request.args.get("topic")
    topic = None
    if topic_arg:
        try:
            topic = _resolve_topic()
        except engine.ValidationError as exc:
            return jsonify({"error": str(exc)}), 400
    return jsonify({
        "student": student,
        "topic": topic or "all",
        "question_results": db.fetch_question_results(student, topic=topic),
    })


@app.route("/api/analysis")
def analysis():
    """Return the latest saved diagnostic in the shape the UI renders."""
    student = _current_student()
    try:
        topic = _resolve_topic()
    except engine.ValidationError as exc:
        return jsonify({"error": str(exc)}), 400
    if not student:
        return jsonify({"student": "", "topic": topic, "analysis": None})

    attempts = [
        a for a in db.fetch_attempts(student, topic=topic)
        if a["stage"] == "diagnostic"
    ]
    if not attempts:
        return jsonify({"student": student, "topic": topic, "analysis": None})

    latest = attempts[-1]
    concepts = engine.topic_concepts(topic)
    weak_areas = [c for c in latest.get("weak_areas", []) if c in concepts]
    explanations = []
    for row in db.fetch_question_results(student, attempt_id=latest["id"], topic=topic):
        question = engine.find_question("diagnostic", row["question_id"], topic)
        if question is None:
            continue
        explanations.append({
            "question_id": question["id"],
            "category": question["category"],
            "category_name": concepts[question["category"]]["name"],
            "difficulty": question["difficulty"],
            "question": question["question"],
            "selected": row["selected"],
            "correct_answer": row["correct_answer"],
            "is_correct": bool(row["is_correct"]),
            "explanation": question["explanation"],
        })

    assignment = db.fetch_latest_assignment(student, topic)
    return jsonify({
        "student": student,
        "topic": topic,
        "analysis": {
            "attempt_id": latest["id"],
            "student": student,
            "topic": topic,
            "topic_name": engine.topic_name(topic),
            "stage": "diagnostic",
            "score": latest["score"],
            "total": latest["total"],
            "percentage": latest["percentage"],
            "category_scores": latest["category_scores"],
            "weak_areas": weak_areas,
            "weak_area_names": [concepts[c]["name"] for c in weak_areas],
            "recommendations": engine.build_recommendations(weak_areas, topic),
            "explanations": explanations,
            "created_at": latest["created_at"],
            "next_step": {
                "ready": True,
                "question_count": len(assignment["question_ids"]) if assignment else 0,
                "message": "Adaptive practice has been prepared from your weak concepts.",
            },
        },
    })


# ---------------------------------------------------------------------------
# Phase: three selectable personalized learning approaches (rule-based; no ML)
# ---------------------------------------------------------------------------

def _latest_diagnostic(student, topic):
    """Latest saved diagnostic for student+topic, or None (read-only)."""
    attempts = [a for a in db.fetch_attempts(student, topic=topic) if a["stage"] == "diagnostic"]
    return attempts[-1] if attempts else None


def _approach_personalization(student, topic):
    """Weak concepts + per-concept accuracy from the learner's real diagnostic."""
    latest = _latest_diagnostic(student, topic) if student else None
    concepts = engine.topic_concepts(topic)
    weak_areas = [c for c in (latest.get("weak_areas", []) if latest else []) if c in concepts]
    accuracy = {}
    if student:
        accuracy = {k: v for k, v in db.fetch_latest_concept_accuracy(student, "diagnostic", topic).items()
                    if k in concepts}
    assessment_id = str(latest["id"]) if latest else None
    return weak_areas, accuracy, assessment_id, latest


@app.route("/api/learning-approaches")
def learning_approaches():
    """List the three learning approaches + current selection + personalization basis."""
    try:
        topic = _resolve_topic()
    except engine.ValidationError as exc:
        return jsonify({"error": str(exc)}), 400
    student = _current_student()
    approaches = engine.list_learning_approaches()
    weak_areas, accuracy, assessment_id, latest = _approach_personalization(student, topic)
    current = db.fetch_latest_selection(student, topic) if student else None
    names = engine.topic_category_names(topic)
    return jsonify({
        "topic": topic,
        "topic_name": engine.topic_name(topic),
        "approaches": approaches,
        "approach_keys": list(engine.LEARNING_APPROACH_KEYS),
        "current_approach": current["approach"] if current else None,
        "current_selection": current,
        "weak_areas": weak_areas,
        "weak_area_names": [names.get(c, c) for c in weak_areas],
        "concept_accuracy": accuracy,
        "assessment_id": assessment_id,
        "has_diagnostic": latest is not None,
        "rule_based": True,
        "trained_ml": False,
    })


@app.route("/api/learning-approach", methods=["POST"])
def choose_learning_approach():
    """Validate + save ONE learning approach; return the personalized learning path.

    Backend-validated; rejects invalid approach identifiers; associates selection
    with correct learner + topic + assessment; idempotent (no duplicate rows on
    back/refresh); does NOT create a duplicate assessment attempt.
    """
    try:
        data = _json_body()
        _check_unknown_fields(data, {"approach", "topic", CSRF_FIELD})
    except engine.ValidationError as exc:
        return jsonify({"error": str(exc)}), 400

    # topic
    try:
        topic = _resolve_topic(data)
    except engine.ValidationError as exc:
        return jsonify({"error": str(exc)}), 400

    # approach: backend validation; invalid rejected
    try:
        approach = engine.validate_approach(data.get("approach", ""))
    except engine.ValidationError as exc:
        return jsonify({"error": str(exc)}), 400

    student = _current_student()
    if not student:
        return jsonify({"error": "Please enter your name."}), 400

    weak_areas, accuracy, assessment_id, latest = _approach_personalization(student, topic)

    # save selection appropriately (idempotent; correct learner+topic+assessment)
    selection = db.save_learning_selection(student, topic, approach, assessment_id)
    session["learning_approach"] = approach
    session["topic"] = topic

    # build genuinely-different personalized learning path from real data
    learning_path = engine.build_learning_path(approach, weak_areas, topic, accuracy)

    # Practice-Based: persist assignment so /api/check + /api/submit(stage=practice)
    # work and progress is recorded; do NOT create a duplicate attempt here.
    if approach == "practice":
        qids = learning_path.get("question_ids", [])
        db.save_practice_assignment(student, weak_areas, qids, topic)
        _store_session_assignment(topic, qids)

    return jsonify({
        "saved": True,
        "approach": approach,
        "selection": selection,
        "topic": topic,
        "topic_name": engine.topic_name(topic),
        "assessment_id": assessment_id,
        "weak_areas": weak_areas,
        "learning_path": learning_path,
    })


@app.route("/api/learning-approach", methods=["GET"])
def current_learning_approach():
    try:
        topic = _resolve_topic()
    except engine.ValidationError as exc:
        return jsonify({"error": str(exc)}), 400
    student = _current_student()
    selection = db.fetch_latest_selection(student, topic) if student else None
    return jsonify({"topic": topic, "approach": selection["approach"] if selection else None,
                    "selection": selection})


@app.route("/api/learning-progress", methods=["POST"])
def record_learning_progress():
    """Record idempotent learning-activity progress (Concept/Example). No scoring change."""
    try:
        data = _json_body()
        _check_unknown_fields(data, {"approach", "topic", "concept", "item_key", "status", "assessment_id", CSRF_FIELD})
    except engine.ValidationError as exc:
        return jsonify({"error": str(exc)}), 400
    try:
        topic = _resolve_topic(data)
    except engine.ValidationError as exc:
        return jsonify({"error": str(exc)}), 400
    try:
        approach = engine.validate_approach(data.get("approach", ""))
    except engine.ValidationError as exc:
        return jsonify({"error": str(exc)}), 400
    student = _current_student()
    if not student:
        return jsonify({"error": "Please enter your name."}), 400
    status = str(data.get("status", "completed")).strip().lower() or "completed"
    if status not in ("completed", "in_progress", "reviewed"):
        return jsonify({"error": "Invalid progress status."}), 400
    assessment_id = data.get("assessment_id")
    if assessment_id is not None and not isinstance(assessment_id, str):
        return jsonify({"error": "assessment_id must be a string."}), 400
    concept = str(data.get("concept", "") or "").strip()
    item_key = str(data.get("item_key", "") or "").strip()[:200]
    progress = db.save_learning_progress(student, topic, approach, concept=concept or None,
                                         item_key=item_key or None, status=status,
                                         assessment_id=(assessment_id or None))
    return jsonify({"saved": True, "progress": progress})


@app.route("/api/learning-progress", methods=["GET"])
def get_learning_progress():
    try:
        topic = _resolve_topic()
    except engine.ValidationError as exc:
        return jsonify({"error": str(exc)}), 400
    student = _current_student()
    approach = request.args.get("approach")
    if approach:
        try:
            approach = engine.validate_approach(approach)
        except engine.ValidationError as exc:
            return jsonify({"error": str(exc)}), 400
    progress = db.fetch_learning_progress(student, topic, approach) if student else []
    return jsonify({"topic": topic, "progress": progress})


# ---------------------------------------------------------------------------
# Google authentication (ID-token flow; session-based like the rest)
# ---------------------------------------------------------------------------

# Simple in-memory rate limit for the Google auth endpoint (per IP).
_GOOGLE_AUTH_RATE_LIMIT = int(os.environ.get("COGNITARA_GOOGLE_AUTH_RATE_LIMIT", "10"))
_GOOGLE_AUTH_RATE_WINDOW = float(os.environ.get("COGNITARA_GOOGLE_AUTH_RATE_WINDOW", "60"))
_google_auth_attempts = {}


def _google_auth_rate_limited():
    key = request.remote_addr or "unknown"
    now = time.monotonic()
    window = _google_auth_attempts.setdefault(key, [])
    window[:] = [ts for ts in window if now - ts < _GOOGLE_AUTH_RATE_WINDOW]
    if len(window) >= _GOOGLE_AUTH_RATE_LIMIT:
        return True
    window.append(now)
    return False


@app.route("/api/auth/google", methods=["POST"])
def auth_google():
    """Verify a Google ID token and establish a secure session.

    The token is verified server-side (signature, issuer, audience,
    expiry, verified email). Only the verified Google subject (``sub``)
    is used as the identity key. Frontend-supplied names/emails are
    never trusted.
    """
    try:
        data = _json_body()
        _check_unknown_fields(data, {"id_token", CSRF_FIELD})
    except engine.ValidationError as exc:
        return jsonify({"error": str(exc)}), 400
    id_token = data.get("id_token")
    if not isinstance(id_token, str) or not id_token.strip():
        return jsonify({"error": "id_token must be a non-empty string."}), 400
    if _google_auth_rate_limited():
        return jsonify({"error": "Too many authentication attempts. Try again later."}), 429
    try:
        claims = google_auth.verify_google_id_token(id_token)
    except google_auth.GoogleAuthConfigError as exc:
        return jsonify({"error": str(exc)}), 503
    except google_auth.GoogleAuthError:
        return jsonify({"error": "Invalid Google ID token."}), 401
    student_name = db.upsert_google_student(
        claims["sub"], claims.get("email"), claims.get("name"), claims.get("picture")
    )
    db.touch_student_last_login(student_name)
    # Establish a fresh session for the identity (session fixation
    # prevention: previous session data is discarded and the CSRF token
    # is rotated).
    session.clear()
    session["student"] = student_name
    session[CSRF_SESSION_KEY] = secrets.token_hex(32)
    return jsonify({
        "authenticated": True,
        "student": student_name,
        "email": claims.get("email", ""),
        "name": claims.get("name") or "",
        "picture": claims.get("picture") or "",
    })


@app.route("/api/auth/me", methods=["GET"])
def auth_me():
    """Return the current session identity (Google sign-in aware).

    Session-only: a request-supplied student value is never trusted.
    """
    session_student = engine.normalise_student(session.get("student", ""))
    if not session_student:
        return jsonify({"authenticated": False, "error": "Not authenticated."}), 401
    info = db.fetch_student_by_name(session_student) or {}
    return jsonify({
        "authenticated": True,
        "student": session_student,
        "email": info.get("google_email") or "",
        "name": info.get("name") or "",
        "picture": info.get("google_picture") or "",
    })


@app.route("/api/auth/logout", methods=["POST"])
def auth_logout():
    """Invalidate the session (CSRF-protected like other state changes)."""
    session.clear()
    return jsonify({"authenticated": False, "logged_out": True})


# ---------------------------------------------------------------------------
# Consistent, safe error handling (no tracebacks / DB details to clients)
# ---------------------------------------------------------------------------

@app.errorhandler(400)
def bad_request(error):
    return jsonify({"error": "Bad request."}), 400


@app.errorhandler(404)
def not_found(error):
    return jsonify({"error": "Endpoint not found."}), 404


@app.errorhandler(405)
def method_not_allowed(error):
    return jsonify({"error": "Method not allowed."}), 405


@app.errorhandler(413)
def request_too_large(error):
    return jsonify({"error": "Request body too large."}), 413


@app.errorhandler(415)
def unsupported_media_type(error):
    return jsonify({"error": "Unsupported media type; use application/json."}), 415


@app.errorhandler(db.DatabaseBusyError)
def database_busy(error):
    return jsonify({"error": "Database is busy; please retry shortly."}), 503


@app.errorhandler(500)
def server_error(error):
    return jsonify({"error": "Internal server error."}), 500


@app.errorhandler(Exception)
def unhandled(error):
    # Never leak tracebacks, database details, secrets, or internals to clients.
    if app.config.get("PROPAGATE_EXCEPTIONS") and app.testing:
        raise
    return jsonify({"error": "Internal server error."}), 500


db.initialize_database()


if __name__ == "__main__":
    # Clear startup error for non-development when secret is missing.
    enforce_secret_configuration()
    port = int(os.environ.get("COGNITARA_PORT", "5000"))
    debug = _debug_requested()  # OFF by default; explicit dev only; never in production.
    app.run(debug=debug, host="127.0.0.1", port=port)
