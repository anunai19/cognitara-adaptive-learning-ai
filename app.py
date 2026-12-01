"""COGNITARA - Multi-topic Adaptive Learning Intervention System (Flask app).

The adaptive behaviour is rule-based and fully explainable. See engine.py for
the rules and topic registry, and db.py for SQLite persistence.
"""

from __future__ import annotations

import hashlib
import json
import os

from flask import Flask, jsonify, render_template, request, session

import db
import engine

app = Flask(
    __name__,
    template_folder="templates",
    static_folder="templates/static",
    static_url_path="/static",
)
app.secret_key = os.environ.get("COGNITARA_SECRET_KEY", "cognitara-dev-session-key")

DB_PATH = db.DB_PATH
CATEGORY_NAMES = engine.CATEGORY_NAMES
RECOMMENDATIONS = engine.CONCEPTS
DIAGNOSTIC_QUESTIONS = engine.DIAGNOSTIC_QUESTIONS
PRACTICE_QUESTIONS = engine.PRACTICE_QUESTIONS

# Re-exported for compatibility with any code that imported these from app.py.
get_db = db.get_db
initialize_database = db.initialize_database
public_question = engine.public_question


def _current_student():
    from_request = engine.normalise_student(request.args.get("student", ""))
    return from_request or engine.normalise_student(session.get("student", ""))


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
    assignments = dict(session.get("practice_assignments") or {})
    ids = assignments.get(topic) or []
    if session.get("practice_topic") == topic and ids:
        return ids
    assignment = db.fetch_latest_assignment(student, topic) if student else None
    return assignment["question_ids"] if assignment else []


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
    if request.method == "DELETE":
        session.pop("student", None)
        session.pop("practice_weak", None)
        session.pop("practice_question_ids", None)
        session.pop("practice_assignments", None)
        session.pop("practice_topic", None)
        return jsonify({"student": "", "cleared": True})
    if request.method == "POST":
        data = request.get_json(silent=True) or {}
        name = engine.normalise_student(data.get("student", ""))
        if not name:
            return jsonify({"error": "Please enter your name."}), 400
        session["student"] = name
        db.upsert_student(name)
        return jsonify({"student": name, "saved": True})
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
    """Give feedback for the current practice set only."""
    data = request.get_json(silent=True) or {}
    stage = str(data.get("stage", "")).strip().lower()
    if stage != "practice":
        return jsonify({"error": "Immediate feedback is available for adaptive practice only."}), 400
    try:
        topic = _resolve_topic(data)
    except engine.ValidationError as exc:
        return jsonify({"error": str(exc)}), 400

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
    data = request.get_json(silent=True) or {}
    student = engine.normalise_student(data.get("student", "")) or engine.normalise_student(session.get("student", ""))
    if not student:
        return jsonify({"error": "Please enter your name."}), 400

    stage = data.get("stage", "")
    if stage not in ("diagnostic", "practice"):
        return jsonify({"error": "Invalid assessment stage."}), 400
    try:
        topic = _resolve_topic(data)
    except engine.ValidationError as exc:
        return jsonify({"error": str(exc)}), 400
    session["student"] = student
    session["topic"] = topic

    answers = data.get("answers", [])
    signature = _answer_signature(answers, topic, stage)
    if db.recent_duplicate(student, topic, stage, signature):
        return jsonify({"error": "This exact answer set was already submitted recently."}), 409

    expected_ids = None
    if stage == "practice":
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


@app.errorhandler(404)
def not_found(error):
    return jsonify({"error": "Endpoint not found."}), 404


@app.errorhandler(405)
def method_not_allowed(error):
    return jsonify({"error": "Method not allowed."}), 405


@app.errorhandler(500)
def server_error(error):
    return jsonify({"error": "Internal server error."}), 500


db.initialize_database()

if __name__ == "__main__":
    port = int(os.environ.get("COGNITARA_PORT", "5000"))
    debug = os.environ.get("COGNITARA_DEBUG", "1") == "1"
    app.run(debug=debug, host="127.0.0.1", port=port)
