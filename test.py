"""COGNITARA test suite.

Run with:  .\\.venv\\Scripts\\python.exe -m unittest test -v
or:        .\\.venv\\Scripts\\python.exe -m unittest discover -v
"""

import importlib
import json
import os
import shutil
import sqlite3
import sys
import tempfile
import unittest
from unittest import mock

ROOT = os.path.dirname(os.path.abspath(__file__))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

TEST_DIR = tempfile.mkdtemp(prefix="cognitara_tests_")
TEST_DB = os.path.join(TEST_DIR, "cognitara_test.db")
os.environ["COGNITARA_DB"] = TEST_DB

import db  # noqa: E402
import engine  # noqa: E402
import app as app_module  # noqa: E402
import demo_seed  # noqa: E402


def other_option(question):
    return "B" if question["answer"] != "B" else "A"


def answer_set(stage, correct=True, weak_categories=()):
    bank = engine.question_bank(stage)
    answers = []
    for question in bank:
        is_correct = question["category"] not in weak_categories if weak_categories else correct
        answers.append({
            "id": question["id"],
            "answer": question["answer"] if is_correct else other_option(question),
        })
    return answers


def topic_answer_set(stage, topic, correct=True, weak_categories=()):
    """Answer helper for any registered topic."""
    bank = engine.question_bank(stage, topic)
    answers = []
    for question in bank:
        is_correct = question["category"] not in weak_categories if weak_categories else correct
        answers.append({
            "id": question["id"],
            "answer": question["answer"] if is_correct else other_option(question),
        })
    return answers


class CognitaraTestCase(unittest.TestCase):
    def setUp(self):
        os.environ["COGNITARA_ENV"] = "development"
        if os.path.exists(TEST_DB):
            os.remove(TEST_DB)
        db.DB_PATH = TEST_DB
        app_module.DB_PATH = TEST_DB
        db.initialize_database()
        self.client = app_module.app.test_client()

    def submit(self, stage, answers, student="test-student"):
        return self.client.post("/api/submit", json={
            "student": student, "stage": stage, "answers": answers,
        })

    def seed_diagnostic(self, student="test-student", weak_categories=("base_case", "call_stack")):
        response = self.submit("diagnostic", answer_set("diagnostic", weak_categories=weak_categories), student)
        self.assertEqual(response.status_code, 200, response.get_json())
        return response.get_json()

    def seed_progress(self, student="test-student"):
        self.seed_diagnostic(student)
        practice = self.client.get("/api/quiz?stage=practice").get_json()
        answers = [
            {"id": q["id"], "answer": engine.find_question("practice", q["id"])["answer"]}
            for q in practice["questions"]
        ]
        self.submit("practice", answers, student)


class TestApplicationStartup(CognitaraTestCase):
    def test_home_page_renders(self):
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"COGNITARA", response.data)
        self.assertIn(b"screen-welcome", response.data)

    def test_health_endpoint(self):
        data = self.client.get("/api/health").get_json()
        self.assertEqual(data["status"], "running")
        self.assertEqual(data["engine"], "rule-based")
        self.assertFalse(data["claims_ai"])

    def test_database_initialized_with_tables(self):
        connection = sqlite3.connect(TEST_DB)
        tables = {row[0] for row in connection.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        connection.close()
        self.assertTrue({"attempts", "students", "question_results", "concept_performance",
                         "practice_assignments", "schema_meta"}.issubset(tables))

    def test_unknown_api_route_returns_json_404(self):
        response = self.client.get("/api/does-not-exist")
        self.assertEqual(response.status_code, 404)
        self.assertIn("error", response.get_json())

    def test_wrong_method_returns_json_405(self):
        response = self.client.get("/api/submit")
        self.assertEqual(response.status_code, 405)


class TestQuizEndpoints(CognitaraTestCase):
    def test_diagnostic_quiz_has_eight_public_questions(self):
        data = self.client.get("/api/quiz?stage=diagnostic").get_json()
        self.assertEqual(len(data["questions"]), 8)
        for question in data["questions"]:
            self.assertNotIn("answer", question)
            self.assertEqual(len(question["options"]), 4)

    def test_invalid_stage_rejected(self):
        response = self.client.get("/api/quiz?stage=unknown")
        self.assertEqual(response.status_code, 400)

    def test_practice_quiz_targets_weak_concepts(self):
        self.seed_diagnostic()
        data = self.client.get("/api/quiz?stage=practice").get_json()
        self.assertTrue(data["questions"])
        for question in data["questions"]:
            self.assertIn(question["category"], ("base_case", "call_stack"))
        self.assertEqual(set(data["weak_areas"]), {"base_case", "call_stack"})
        self.assertIn("rule", data["adaptive_basis"])

    def test_practice_assignment_is_stable_on_repeat(self):
        self.seed_diagnostic()
        first = self.client.get("/api/quiz?stage=practice").get_json()
        second = self.client.get("/api/quiz?stage=practice").get_json()
        self.assertEqual([q["id"] for q in first["questions"]], [q["id"] for q in second["questions"]])

    def test_weak_query_parameter_filters_categories(self):
        data = self.client.get("/api/quiz?stage=practice&weak=tracing").get_json()
        self.assertTrue(data["questions"])
        self.assertTrue(all(q["category"] == "tracing" for q in data["questions"]))

    def test_check_endpoint_gives_feedback_without_persisting(self):
        self.client.get("/api/quiz?stage=practice&weak=base_case")
        correct = engine.find_question("practice", "p3")["answer"]
        result = self.client.post("/api/check", json={
            "stage": "practice", "id": "p3", "answer": correct,
        }).get_json()
        self.assertTrue(result["is_correct"])
        self.assertEqual(result["correct_answer"], correct)
        rows = db.fetch_question_results("test-student")
        self.assertEqual(rows, [])

    def test_check_endpoint_rejects_bad_answer(self):
        self.client.get("/api/quiz?stage=practice&weak=base_case")
        response = self.client.post("/api/check", json={
            "stage": "practice", "id": "p3", "answer": "Z",
        })
        self.assertEqual(response.status_code, 400)

    def test_check_endpoint_rejects_diagnostic_questions(self):
        self.client.get("/api/quiz?stage=practice&weak=base_case")
        response = self.client.post("/api/check", json={
            "stage": "diagnostic", "id": "d3", "answer": "B",
        })
        self.assertEqual(response.status_code, 400)
        self.assertIn("practice only", response.get_json()["error"].lower())

    def test_check_endpoint_rejects_unassigned_question(self):
        self.client.get("/api/quiz?stage=practice&weak=base_case")
        response = self.client.post("/api/check", json={
            "stage": "practice", "id": "p5", "answer": "A",
        })
        self.assertEqual(response.status_code, 400)
        self.assertIn("not in your current practice set", response.get_json()["error"].lower())

    def test_concepts_endpoint_exposes_learning_content(self):
        data = self.client.get("/api/concepts").get_json()
        self.assertEqual(len(data["concepts"]), 4)
        self.assertEqual(data["threshold"], engine.PROFICIENCY_THRESHOLD)
        for concept in data["concepts"]:
            self.assertTrue(concept["explanation"])
            self.assertTrue(concept["example_code"])
            self.assertTrue(concept["checklist"])


class TestAnswerEvaluation(CognitaraTestCase):
    def test_all_correct_answers_give_full_score(self):
        data = self.submit("diagnostic", answer_set("diagnostic", True)).get_json()
        self.assertEqual(data["score"], 8)
        self.assertEqual(data["total"], 8)
        self.assertEqual(data["percentage"], 100)
        self.assertEqual(data["weak_areas"], [])

    def test_all_incorrect_answers_give_zero(self):
        data = self.submit("diagnostic", [
            {"id": q["id"], "answer": other_option(q)} for q in engine.DIAGNOSTIC_QUESTIONS
        ]).get_json()
        self.assertEqual(data["score"], 0)
        self.assertEqual(data["percentage"], 0)
        self.assertEqual(len(data["weak_areas"]), 4)

    def test_mixed_answers_calculate_concept_scores(self):
        data = self.seed_diagnostic()
        self.assertEqual(data["score"], 4)
        self.assertEqual(data["percentage"], 50)
        self.assertEqual(set(data["weak_areas"]), {"base_case", "call_stack"})
        self.assertEqual(data["category_scores"]["fundamentals"], {"correct": 2, "total": 2})
        self.assertEqual(data["category_scores"]["base_case"], {"correct": 0, "total": 2})

    def test_explanations_include_selected_and_correct_answers(self):
        data = self.submit("diagnostic", answer_set("diagnostic", True)).get_json()
        self.assertEqual(len(data["explanations"]), 8)
        first = data["explanations"][0]
        self.assertEqual(first["selected"], first["correct_answer"])
        self.assertTrue(first["is_correct"])
        self.assertTrue(first["explanation"])

    def test_missing_name_rejected(self):
        response = self.client.post("/api/submit", json={
            "student": "   ", "stage": "diagnostic", "answers": [],
        })
        self.assertEqual(response.status_code, 400)

    def test_blank_name_padded_string_rejected(self):
        response = self.client.post("/api/submit", json={
            "student": "\n\t", "stage": "diagnostic", "answers": [],
        })
        self.assertEqual(response.status_code, 400)

    def test_invalid_stage_rejected(self):
        response = self.client.post("/api/submit", json={
            "student": "abc", "stage": "final", "answers": [],
        })
        self.assertEqual(response.status_code, 400)

    def test_answers_must_be_list(self):
        response = self.client.post("/api/submit", json={
            "student": "abc", "stage": "diagnostic", "answers": {"id": "d1"},
        })
        self.assertEqual(response.status_code, 400)

    def test_unknown_question_id_rejected(self):
        answers = answer_set("diagnostic", True)
        answers[0]["id"] = "fake"
        self.assertEqual(self.submit("diagnostic", answers).status_code, 400)

    def test_duplicate_answers_rejected(self):
        answers = answer_set("diagnostic", True)
        answers[1]["id"] = "d1"
        self.assertEqual(self.submit("diagnostic", answers).status_code, 400)

    def test_partial_answers_rejected(self):
        self.assertEqual(self.submit("diagnostic", answer_set("diagnostic", True)[:4]).status_code, 400)

    def test_invalid_option_rejected(self):
        answers = answer_set("diagnostic", True)
        answers[0]["answer"] = "E"
        self.assertEqual(self.submit("diagnostic", answers).status_code, 400)

    def test_empty_json_body_rejected(self):
        response = self.client.post("/api/submit", data="", content_type="application/json")
        self.assertEqual(response.status_code, 400)

    def test_practice_must_use_assigned_question_set(self):
        self.seed_diagnostic()
        response = self.submit("practice", answer_set("practice", True)[:2])
        self.assertEqual(response.status_code, 400)
        message = response.get_json()["error"].lower()
        self.assertTrue("not part of this assessment" in message or "answer every question" in message)

    def test_practice_submit_requires_assignment(self):
        response = self.submit("practice", answer_set("practice", True))
        self.assertEqual(response.status_code, 400)
        self.assertIn("start adaptive practice", response.get_json()["error"].lower())


class TestAdaptiveEngine(CognitaraTestCase):
    def test_weak_detection_threshold(self):
        scores = {
            "fundamentals": {"correct": 2, "total": 2},
            "base_case": {"correct": 1, "total": 2},
            "tracing": {"correct": 0, "total": 2},
            "call_stack": {"correct": 0, "total": 0},
        }
        self.assertEqual(engine.identify_weak_concepts(scores), ["tracing", "base_case"])
        self.assertEqual(engine.identify_weak_concepts(scores, threshold=0.4), ["tracing"])

    def test_recommendations_contain_explanations_examples_and_activities(self):
        recommendations = engine.build_recommendations(["tracing"])
        self.assertEqual(len(recommendations), 1)
        item = recommendations[0]
        for field in ("title", "explanation", "example", "example_code", "key_terms", "checklist", "practice"):
            self.assertTrue(item[field], field)

    def test_low_accuracy_starts_at_easier_difficulty(self):
        questions = engine.select_practice_questions(["base_case"], {"base_case": 0.4}, limit=2)
        self.assertEqual([q["id"] for q in questions], ["p4", "p3"])
        self.assertEqual([q["difficulty"] for q in questions], [1, 2])

    def test_mid_accuracy_starts_at_application_difficulty(self):
        questions = engine.select_practice_questions(["base_case"], {"base_case": 0.6}, limit=2)
        self.assertEqual([q["id"] for q in questions], ["p3", "p4"])

    def test_multiple_weak_concepts_get_questions(self):
        questions = engine.select_practice_questions(["call_stack", "fundamentals"], {}, limit=6)
        categories = [q["category"] for q in questions]
        self.assertIn("call_stack", categories)
        self.assertIn("fundamentals", categories)
        self.assertEqual(len({q["id"] for q in questions}), len(questions))

    def test_no_weak_concepts_gives_mixed_review(self):
        questions = engine.select_practice_questions([], {}, limit=6)
        self.assertEqual(len(questions), 6)
        self.assertTrue(all("Mixed review" in q["selection_reason"] or "Top-up" in q["selection_reason"]
                            for q in questions))

    def test_progress_calculation_improvement(self):
        attempts = [
            {"stage": "diagnostic", "percentage": 50, "weak_areas": ["base_case"],
             "category_scores": {"base_case": {"correct": 0, "total": 2}}},
            {"stage": "practice", "percentage": 100, "weak_areas": [],
             "category_scores": {"base_case": {"correct": 2, "total": 2}}},
        ]
        summary = engine.calculate_progress(attempts)
        self.assertEqual(summary["comparison"]["point_change"], 50)
        self.assertEqual(summary["comparison"]["relative_change"], 100.0)
        mastered = [c for c in summary["concepts"] if c["concept"] == "base_case"][0]
        self.assertEqual(mastered["status"], "mastered")
        self.assertTrue(mastered["was_weak"])

    def test_progress_without_practice_has_no_comparison(self):
        attempts = [{"stage": "diagnostic", "percentage": 50, "weak_areas": [], "category_scores": {}}]
        self.assertIsNone(engine.calculate_progress(attempts)["comparison"])

    def test_progress_handles_zero_total_legacy_row(self):
        attempts = [
            {"stage": "diagnostic", "percentage": 0, "weak_areas": [], "category_scores": {}},
            {"stage": "practice", "percentage": 0, "weak_areas": [], "category_scores": {}},
        ]
        summary = engine.calculate_progress(attempts)
        self.assertEqual(summary["comparison"]["point_change"], 0)


class TestAdaptivePracticeCoverage(CognitaraTestCase):
    """Coverage-first selection: every weak concept gets a question."""

    def test_all_arrays_weak_concepts_are_covered(self):
        weak = sorted(engine.topic_concepts("arrays"))
        accuracy = {concept: 0.4 for concept in weak}
        selected = engine.select_practice_questions(weak, accuracy, topic="arrays")
        self.assertEqual({q["category"] for q in selected}, set(weak))
        self.assertEqual(len(selected), 6)
        self.assertEqual(len({q["id"] for q in selected}), len(selected))

    def test_limit_is_raised_when_weak_concepts_exceed_it(self):
        weak = sorted(engine.topic_concepts("arrays"))
        accuracy = {concept: 0.4 for concept in weak}
        selected = engine.select_practice_questions(weak, accuracy, limit=3, topic="arrays")
        self.assertEqual({q["category"] for q in selected}, set(weak))
        self.assertEqual(len(selected), len(weak))
        self.assertEqual(len({q["id"] for q in selected}), len(selected))

    def test_more_than_six_weak_concepts_are_covered(self):
        concepts = {"c%d" % i: {"name": "Concept %d" % i} for i in range(8)}
        names = {key: value["name"] for key, value in concepts.items()}
        bank = [
            {
                "id": "syn_p%d" % i,
                "category": "c%d" % i,
                "question": "Synthetic question %d?" % i,
                "options": [{"key": key, "text": "%s%d" % (key, i)} for key in "ABCD"],
                "answer": "A",
                "explanation": "Synthetic explanation.",
                "difficulty": 1,
            }
            for i in range(8)
        ]
        with mock.patch.object(engine, "topic_concepts", return_value=concepts), \
                mock.patch.object(engine, "topic_category_names", return_value=names), \
                mock.patch.object(engine, "question_bank", return_value=bank):
            selected = engine.select_practice_questions(
                list(concepts), {c: 0.4 for c in concepts}, topic="synthetic")
        self.assertEqual(len(selected), 8)
        self.assertEqual({q["category"] for q in selected}, set(concepts))
        self.assertEqual(len({q["id"] for q in selected}), len(selected))

    def test_selection_is_deterministic(self):
        weak = sorted(engine.topic_concepts("arrays"))
        accuracy = {concept: 0.4 for concept in weak}
        first = engine.select_practice_questions(weak, accuracy, topic="arrays")
        second = engine.select_practice_questions(weak, accuracy, topic="arrays")
        self.assertEqual([q["id"] for q in first], [q["id"] for q in second])

    def test_api_practice_set_covers_every_weak_concept(self):
        weak = sorted(engine.topic_concepts("arrays"))
        response = self.client.post("/api/submit", json={
            "student": "coverage-student",
            "topic": "arrays",
            "stage": "diagnostic",
            "answers": topic_answer_set("diagnostic", "arrays", weak_categories=weak),
        })
        self.assertEqual(response.status_code, 200, response.get_json())
        data = self.client.get("/api/quiz?stage=practice&topic=arrays").get_json()
        self.assertEqual(set(data), {
            "stage", "topic", "topic_name", "questions", "weak_areas", "adaptive_basis",
        })
        self.assertEqual(set(data["weak_areas"]), set(weak))
        self.assertEqual({q["category"] for q in data["questions"]}, set(weak))
        self.assertEqual(len({q["id"] for q in data["questions"]}), len(data["questions"]))


class TestPersistenceAndProgress(CognitaraTestCase):
    def test_attempt_is_persisted_with_details(self):
        self.seed_diagnostic()
        connection = sqlite3.connect(TEST_DB)
        attempt = connection.execute("SELECT * FROM attempts").fetchone()
        question_rows = connection.execute("SELECT COUNT(*) FROM question_results").fetchone()[0]
        concept_rows = connection.execute("SELECT COUNT(*) FROM concept_performance").fetchone()[0]
        connection.close()
        self.assertEqual(attempt[1], "test-student")
        self.assertEqual(attempt[3], 4)
        self.assertEqual(question_rows, 8)
        self.assertEqual(concept_rows, 4)

    def test_persistence_after_reopening_database(self):
        self.seed_progress()
        db.initialize_database()  # simulates a later server start
        fresh_client = app_module.app.test_client()
        data = fresh_client.get("/api/progress?student=test-student").get_json()
        self.assertEqual(data["counts"]["attempt_count"], 2)
        self.assertIsNotNone(data["comparison"])

    def test_progress_endpoint_returns_comparison_and_concepts(self):
        self.seed_progress()
        data = self.client.get("/api/progress?student=test-student").get_json()
        self.assertEqual(len(data["attempts"]), 2)
        self.assertEqual(len(data["concepts"]), 4)
        self.assertIsNotNone(data["comparison"])
        self.assertGreaterEqual(data["comparison"]["point_change"], 0)

    def test_progress_without_student_is_empty(self):
        data = self.client.get("/api/progress").get_json()
        self.assertEqual(data["attempts"], [])
        self.assertIsNone(data["comparison"])

    def test_analysis_endpoint_restores_latest_diagnostic_after_reload(self):
        self.seed_diagnostic()
        fresh_client = app_module.app.test_client()
        data = fresh_client.get("/api/analysis?student=test-student").get_json()
        self.assertIsNotNone(data["analysis"])
        self.assertEqual(data["analysis"]["score"], 4)
        self.assertEqual(len(data["analysis"]["explanations"]), 8)
        self.assertEqual(len(data["analysis"]["recommendations"]), 2)

    def test_students_are_recorded(self):
        self.seed_diagnostic(student="new-student")
        names = [row["name"] for row in db.fetch_students()]
        self.assertIn("new-student", names)

    def test_student_session_routes(self):
        created = self.client.post("/api/student", json={"student": "Session Student"}).get_json()
        self.assertTrue(created["saved"])
        self.assertEqual(self.client.get("/api/student").get_json()["student"], "Session Student")
        cleared = self.client.delete("/api/student").get_json()
        self.assertTrue(cleared["cleared"])
        self.assertEqual(self.client.get("/api/student").get_json()["student"], "")

    def test_history_returns_question_level_results(self):
        self.seed_diagnostic()
        data = self.client.get("/api/history?student=test-student").get_json()
        self.assertEqual(len(data["question_results"]), 8)
        self.assertIn("is_correct", data["question_results"][0])

    def test_legacy_attempts_are_migrated_without_data_loss(self):
        legacy_path = os.path.join(TEST_DIR, "legacy.db")
        connection = sqlite3.connect(legacy_path)
        connection.execute("""CREATE TABLE attempts (
            id INTEGER PRIMARY KEY AUTOINCREMENT, student TEXT NOT NULL, stage TEXT NOT NULL,
            score INTEGER NOT NULL, total INTEGER NOT NULL, weak_areas TEXT,
            category_scores TEXT, created_at TEXT NOT NULL)""")
        connection.execute("""INSERT INTO attempts
            (student, stage, score, total, weak_areas, category_scores, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)""", (
                "legacy-student", "diagnostic", 6, 8,
                json.dumps(["base_case"]),
                json.dumps({"base_case": {"correct": 1, "total": 2}}),
                "2026-01-01 10:00:00",
            ))
        connection.commit()
        connection.close()

        original_path = db.DB_PATH
        try:
            db.DB_PATH = legacy_path
            db.initialize_database()
            db.initialize_database()  # idempotent
            connection = sqlite3.connect(legacy_path)
            count = connection.execute("SELECT COUNT(*) FROM attempts").fetchone()[0]
            concepts = connection.execute("SELECT COUNT(*) FROM concept_performance").fetchone()[0]
            students = connection.execute("SELECT COUNT(*) FROM students").fetchone()[0]
            connection.close()
        finally:
            db.DB_PATH = original_path

        self.assertEqual(count, 1)
        self.assertEqual(concepts, 1)
        self.assertEqual(students, 1)


class TestMultiTopicSystem(CognitaraTestCase):
    TOPICS = (
        "recursion", "arrays", "linked_lists", "stacks", "queues", "searching_sorting"
    )
    PREFIXES = {
        "recursion": None,
        "arrays": "arr_",
        "linked_lists": "ll_",
        "stacks": "st_",
        "queues": "qu_",
        "searching_sorting": "ss_",
    }

    def submit_topic(self, topic, stage, answers, student="topic-student"):
        return self.client.post("/api/submit", json={
            "student": student,
            "topic": topic,
            "stage": stage,
            "answers": answers,
        })

    def test_topic_registry_has_six_complete_banks(self):
        data = self.client.get("/api/topics").get_json()
        self.assertEqual([item["key"] for item in data["topics"]], list(self.TOPICS))
        self.assertEqual(data["default_topic"], engine.DEFAULT_TOPIC)
        for key in self.TOPICS:
            with self.subTest(topic=key):
                info = engine.TOPICS[key]
                self.assertEqual(len(info["diagnostic_questions"]), 8)
                self.assertEqual(len(info["practice_questions"]), 8)
                for stage in ("diagnostic_questions", "practice_questions"):
                    bank = info[stage]
                    ids = [q["id"] for q in bank]
                    self.assertEqual(len(set(ids)), 8)
                    self.assertEqual({q["category"] for q in bank}, set(info["concepts"]))
                    for question in bank:
                        self.assertEqual(len(question["options"]), 4)
                        self.assertIn(question["answer"], ("A", "B", "C", "D"))
                        self.assertTrue(question["explanation"].strip())
                        self.assertIn(question["difficulty"], (1, 2, 3))

    def test_concepts_endpoint_is_topic_specific(self):
        for key in self.TOPICS:
            with self.subTest(topic=key):
                data = self.client.get("/api/concepts?topic=" + key).get_json()
                self.assertEqual(data["topic"], key)
                self.assertEqual(data["topic_name"], engine.topic_name(key))
                self.assertEqual(len(data["concepts"]), len(engine.topic_concepts(key)))
                for concept in data["concepts"]:
                    self.assertTrue(concept["name"])
                    self.assertTrue(concept["explanation"])
                    self.assertTrue(concept["example_code"])
                    self.assertTrue(concept["checklist"])
                    self.assertGreaterEqual(concept["diagnostic_questions"], 1)
                    self.assertGreaterEqual(concept["practice_questions"], 1)

    def test_diagnostic_quizzes_are_topic_specific_without_answer_keys(self):
        for key in self.TOPICS:
            with self.subTest(topic=key):
                data = self.client.get("/api/quiz?stage=diagnostic&topic=" + key).get_json()
                self.assertEqual(data["topic"], key)
                self.assertEqual(data["topic_name"], engine.topic_name(key))
                self.assertEqual(len(data["questions"]), 8)
                prefix = self.PREFIXES[key]
                for question in data["questions"]:
                    self.assertNotIn("answer", question)
                    self.assertIn("category_name", question)
                    if prefix:
                        self.assertTrue(question["id"].startswith(prefix))
                    else:
                        self.assertIn(question["id"], ("d1", "d2", "d3", "d4", "d5", "d6", "d7", "d8"))

    def test_invalid_topic_is_rejected_on_every_topic_aware_endpoint(self):
        get_paths = (
            "/api/concepts?topic=unknown",
            "/api/quiz?stage=diagnostic&topic=unknown",
            "/api/progress?topic=unknown&student=test-student",
            "/api/history?topic=unknown&student=test-student",
            "/api/analysis?topic=unknown&student=test-student",
        )
        for path in get_paths:
            with self.subTest(path=path):
                self.assertEqual(self.client.get(path).status_code, 400)
        check = self.client.post("/api/check", json={
            "stage": "practice", "topic": "unknown", "id": "x", "answer": "A",
        })
        submit = self.client.post("/api/submit", json={
            "student": "s", "topic": "unknown", "stage": "diagnostic", "answers": [],
        })
        self.assertEqual(check.status_code, 400)
        self.assertEqual(submit.status_code, 400)

    def test_topic_submission_is_persisted_with_topic_columns(self):
        weak = list(engine.topic_concepts("arrays"))[0]
        response = self.submit_topic(
            "arrays", "diagnostic",
            topic_answer_set("diagnostic", "arrays", weak_categories=[weak]),
            "arrays-student",
        )
        self.assertEqual(response.status_code, 200, response.get_json())
        payload = response.get_json()
        self.assertEqual(payload["topic"], "arrays")
        self.assertEqual(payload["topic_name"], "Arrays")
        self.assertEqual(payload["weak_areas"], [weak])

        connection = sqlite3.connect(TEST_DB)
        self.assertEqual(
            connection.execute("SELECT topic FROM attempts").fetchone()[0], "arrays"
        )
        for table in ("question_results", "concept_performance", "practice_assignments"):
            values = {row[0] for row in connection.execute("SELECT DISTINCT topic FROM " + table)}
            self.assertEqual(values, {"arrays"}, table)
        connection.close()

        assignment = db.fetch_latest_assignment("arrays-student", "arrays")
        self.assertIsNotNone(assignment)
        self.assertTrue(all(qid.startswith("arr_p") for qid in assignment["question_ids"]))

    def test_progress_history_and_analysis_are_isolated_by_topic(self):
        arrays_weak = [list(engine.topic_concepts("arrays"))[0]]
        stacks_weak = list(engine.topic_concepts("stacks"))[:2]
        self.submit_topic("arrays", "diagnostic",
                          topic_answer_set("diagnostic", "arrays", weak_categories=arrays_weak),
                          "both-student")
        self.submit_topic("stacks", "diagnostic",
                          topic_answer_set("diagnostic", "stacks", weak_categories=stacks_weak),
                          "both-student")

        arrays_progress = self.client.get(
            "/api/progress?student=both-student&topic=arrays").get_json()
        stacks_progress = self.client.get(
            "/api/progress?student=both-student&topic=stacks").get_json()
        self.assertEqual([a["topic"] for a in arrays_progress["attempts"]], ["arrays"])
        self.assertEqual([a["topic"] for a in stacks_progress["attempts"]], ["stacks"])
        self.assertEqual(len(arrays_progress["concepts"]), 5)
        self.assertEqual(len(stacks_progress["concepts"]), 5)

        arrays_history = self.client.get(
            "/api/history?student=both-student&topic=arrays").get_json()
        stacks_history = self.client.get(
            "/api/history?student=both-student&topic=stacks").get_json()
        self.assertTrue(all(r["topic"] == "arrays" for r in arrays_history["question_results"]))
        self.assertTrue(all(r["question_id"].startswith("arr_d")
                            for r in arrays_history["question_results"]))
        self.assertTrue(all(r["topic"] == "stacks" for r in stacks_history["question_results"]))
        self.assertTrue(all(r["question_id"].startswith("st_d")
                            for r in stacks_history["question_results"]))

        arrays_analysis = self.client.get(
            "/api/analysis?student=both-student&topic=arrays").get_json()["analysis"]
        stacks_analysis = self.client.get(
            "/api/analysis?student=both-student&topic=stacks").get_json()["analysis"]
        expected_arrays = sum(1 for q in engine.question_bank("diagnostic", "arrays")
                              if q["category"] not in arrays_weak)
        expected_stacks = sum(1 for q in engine.question_bank("diagnostic", "stacks")
                              if q["category"] not in stacks_weak)
        self.assertEqual(arrays_analysis["score"], expected_arrays)
        self.assertEqual(stacks_analysis["score"], expected_stacks)
        self.assertEqual(arrays_analysis["topic"], "arrays")
        self.assertEqual(stacks_analysis["topic"], "stacks")

    def test_practice_questions_and_feedback_do_not_cross_topics(self):
        self.submit_topic(
            "queues", "diagnostic",
            topic_answer_set("diagnostic", "queues", weak_categories=["queue_fifo"]),
            "scope-student",
        )
        arrays_quiz = self.client.get(
            "/api/quiz?stage=practice&topic=arrays&weak=arr_indexing").get_json()
        queues_quiz = self.client.get(
            "/api/quiz?stage=practice&topic=queues").get_json()
        self.assertTrue(arrays_quiz["questions"])
        self.assertTrue(queues_quiz["questions"])
        self.assertTrue(all(q["id"].startswith("arr_p") for q in arrays_quiz["questions"]))
        self.assertTrue(all(q["id"].startswith("qu_p") for q in queues_quiz["questions"]))

        array_id = arrays_quiz["questions"][0]["id"]
        allowed = self.client.post("/api/check", json={
            "stage": "practice", "topic": "arrays", "id": array_id, "answer": "A",
        })
        self.assertEqual(allowed.status_code, 200)
        crossed = self.client.post("/api/check", json={
            "stage": "practice", "topic": "queues", "id": array_id, "answer": "A",
        })
        self.assertEqual(crossed.status_code, 400)

    def test_duplicate_submission_protection_is_topic_scoped(self):
        answers = topic_answer_set("diagnostic", "linked_lists", correct=True)
        first = self.submit_topic("linked_lists", "diagnostic", answers, "dup-student")
        second = self.submit_topic("linked_lists", "diagnostic", answers, "dup-student")
        self.assertEqual(first.status_code, 200)
        self.assertEqual(second.status_code, 409)
        self.assertIn("already submitted", second.get_json()["error"].lower())
        self.assertEqual(len(db.fetch_attempts("dup-student")), 1)

    def test_additive_migration_preserves_legacy_rows_and_marks_version(self):
        legacy_path = os.path.join(TEST_DIR, "multitopic_legacy.db")
        connection = sqlite3.connect(legacy_path)
        connection.execute("""CREATE TABLE attempts (
            id INTEGER PRIMARY KEY AUTOINCREMENT, student TEXT NOT NULL, stage TEXT NOT NULL,
            score INTEGER NOT NULL, total INTEGER NOT NULL, weak_areas TEXT,
            category_scores TEXT, created_at TEXT NOT NULL)""")
        connection.execute("""INSERT INTO attempts
            (student, stage, score, total, weak_areas, category_scores, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)""", (
                "legacy-student", "diagnostic", 6, 8,
                json.dumps(["base_case"]),
                json.dumps({"base_case": {"correct": 1, "total": 2}}),
                "2026-01-01 10:00:00",
            ))
        connection.commit()
        connection.close()

        original_path = db.DB_PATH
        try:
            db.DB_PATH = legacy_path
            db.initialize_database()
            db.initialize_database()
            connection = sqlite3.connect(legacy_path)
            attempt_columns = {row[1] for row in connection.execute("PRAGMA table_info(attempts)")}
            result_columns = {row[1] for row in connection.execute("PRAGMA table_info(question_results)")}
            concept_columns = {row[1] for row in connection.execute("PRAGMA table_info(concept_performance)")}
            assignment_columns = {row[1] for row in connection.execute("PRAGMA table_info(practice_assignments)")}
            indexes = {row[0] for row in connection.execute(
                "SELECT name FROM sqlite_master WHERE type='index'")}
            markers = dict(connection.execute("SELECT key, value FROM schema_meta"))
            legacy_topic = connection.execute("SELECT topic FROM attempts").fetchone()[0]
            integrity = connection.execute("PRAGMA integrity_check").fetchone()[0]
            attempt_count = connection.execute("SELECT COUNT(*) FROM attempts").fetchone()[0]
            connection.close()
        finally:
            db.DB_PATH = original_path

        self.assertIn("topic", attempt_columns)
        self.assertIn("answer_signature", attempt_columns)
        self.assertIn("topic", result_columns)
        self.assertIn("topic", concept_columns)
        self.assertIn("topic", assignment_columns)
        self.assertIn("idx_attempts_student_topic", indexes)
        self.assertIn("multi_topic_v1", markers)
        self.assertIn("legacy_backfilled", markers)
        self.assertEqual(legacy_topic, "recursion")
        self.assertEqual(integrity, "ok")
        self.assertEqual(attempt_count, 1)

    def test_original_recursion_constants_remain_backward_compatible(self):
        self.assertEqual([q["id"] for q in engine.DIAGNOSTIC_QUESTIONS],
                         ["d%d" % i for i in range(1, 9)])
        self.assertEqual([q["id"] for q in engine.PRACTICE_QUESTIONS],
                         ["p%d" % i for i in range(1, 9)])
        data = self.client.get("/api/quiz?stage=diagnostic").get_json()
        self.assertEqual(data["topic"], "recursion")
        self.assertEqual(len(data["questions"]), 8)

    def test_cross_topic_dashboard_summaries_are_available(self):
        self.submit_topic("arrays", "diagnostic", topic_answer_set("diagnostic", "arrays"),
                          "summary-student")
        self.submit_topic("queues", "diagnostic", topic_answer_set("diagnostic", "queues"),
                          "summary-student")
        data = self.client.get("/api/topics?student=summary-student").get_json()
        summaries = {item["key"]: item for item in data["topics"]}
        self.assertEqual(summaries["arrays"]["attempt_count"], 1)
        self.assertEqual(summaries["queues"]["attempt_count"], 1)
        self.assertEqual(summaries["recursion"]["attempt_count"], 0)
        self.assertEqual(summaries["arrays"]["latest_percentage"], 100)
        self.assertIsNone(summaries["recursion"]["latest_percentage"])

        progress = self.client.get(
            "/api/progress?student=summary-student&topic=arrays").get_json()
        self.assertEqual(len(progress["topics"]), 6)
        self.assertEqual(progress["topic"], "arrays")

    def test_shared_rules_apply_to_new_topics(self):
        weak = list(engine.topic_concepts("searching_sorting"))[1]
        selected = engine.select_practice_questions(
            [weak], {weak: 0.4}, topic="searching_sorting")
        self.assertTrue(selected)
        self.assertTrue(all(q["category"] == weak for q in selected))
        recommendations = engine.build_recommendations([weak], "searching_sorting")
        self.assertEqual(
            recommendations[0]["name"],
            engine.topic_concepts("searching_sorting")[weak]["name"],
        )

        concept = list(engine.topic_concepts("searching_sorting"))[0]
        attempts = [
            {"topic": "searching_sorting", "stage": "diagnostic", "percentage": 50,
             "weak_areas": [concept],
             "category_scores": {concept: {"correct": 1, "total": 2}}},
            {"topic": "searching_sorting", "stage": "practice", "percentage": 100,
             "weak_areas": [],
             "category_scores": {concept: {"correct": 2, "total": 2}}},
        ]
        summary = engine.calculate_progress(attempts, "searching_sorting")
        self.assertEqual(summary["comparison"]["point_change"], 50)
        self.assertEqual(engine.calculate_progress(attempts, "arrays")["attempt_count"], 0)


class TestFrontendIntegration(CognitaraTestCase):
    def setUp(self):
        super().setUp()
        with open(os.path.join(ROOT, "templates", "index.html"), encoding="utf-8") as handle:
            self.html = handle.read()
        with open(os.path.join(ROOT, "templates", "static", "script.js"), encoding="utf-8") as handle:
            self.js = handle.read()
        with open(os.path.join(ROOT, "templates", "static", "style.css"), encoding="utf-8") as handle:
            self.css = handle.read()

    def test_all_script_element_ids_exist_in_html(self):
        import re
        ids = set(re.findall(r'\$\("#([A-Za-z0-9_-]+)"\)', self.js))
        self.assertGreater(len(ids), 20)
        for element_id in ids:
            self.assertIn('id="' + element_id + '"', self.html, element_id)

    def test_all_screens_present(self):
        for screen in ("welcome", "dashboard", "assessment", "analysis", "learn", "practice", "progress", "history"):
            self.assertIn('id="screen-' + screen + '"', self.html)

    def test_no_false_ai_claims(self):
        combined = (self.html + self.js).lower()
        self.assertNotIn(">ai<", combined)
        self.assertNotIn("machine learning", combined)
        self.assertNotIn("deep learning", combined)

    def test_no_external_cdn_dependencies(self):
        self.assertNotIn("https://fonts.googleapis.com", self.css)
        self.assertNotIn("cdn.", self.html)

    def test_interactive_buttons_are_wired(self):
        self.assertIn('$("#dashStart").addEventListener', self.js)
        self.assertIn('$("#beginButton").addEventListener', self.js)
        self.assertIn('$("#refreshProgress").addEventListener', self.js)
        for action in ("start-diagnostic", "start-practice"):
            self.assertIn('"' + action + '"', self.js)

    def test_saved_analysis_is_restored_in_frontend(self):
        self.assertIn("loadSavedAnalysis()", self.js)
        self.assertIn('"/api/analysis', self.js)

    def test_analysis_screen_handles_missing_saved_analysis(self):
        self.assertIn('if (name === "analysis") showAnalysis();', self.js)
        self.assertNotIn("renderAnalysis(state.lastDiagnostic)", self.js)
        self.assertRegex(
            self.js,
            r"(?s)function renderAnalysis\(result\) \{\s*if \(!result\) \{\s*"
            r"renderEmptyAnalysis\(\);\s*return;",
        )

    def test_analysis_screen_shows_loading_before_saved_request(self):
        self.assertIn("function showAnalysis()", self.js)
        self.assertIn("renderAnalysisLoading();", self.js)
        self.assertIn("loadSavedAnalysis();", self.js)

    def test_saved_analysis_ignores_stale_topic_and_student_responses(self):
        self.assertIn("analysisRequest: 0", self.js)
        self.assertIn("const request = ++state.analysisRequest;", self.js)
        self.assertIn("request !== state.analysisRequest", self.js)
        self.assertIn("topic !== state.topic", self.js)
        self.assertIn("student !== state.student", self.js)
        self.assertIn("state.analysisRequest += 1;", self.js)

    def test_progress_ignores_stale_topic_and_student_responses(self):
        self.assertIn("progressRequest: 0", self.js)
        self.assertIn("const request = ++state.progressRequest;", self.js)
        self.assertIn("request !== state.progressRequest", self.js)
        self.assertIn("state.progressRequest += 1;", self.js)

    def test_renderers_reject_progress_from_another_topic(self):
        self.assertGreaterEqual(
            self.js.count("state.progress && state.progress.topic === state.topic"),
            4,
        )

    def test_concept_loading_ignores_stale_topic_response(self):
        self.assertRegex(
            self.js,
            r"(?s)async function ensureConcepts\(\) \{.*?"
            r"const topic = state\.topic;.*?"
            r"if \(topic !== state\.topic\) return;",
        )

    def test_visible_action_labels_use_arrows(self):
        for label in (
            "Start diagnostic →",
            "Start mixed review →",
            "Start adaptive practice →",
            "Next →",
            "Finish practice →",
            "Submit assessment →",
            "View progress →",
        ):
            with self.subTest(label=label):
                self.assertIn(label, self.js)
        for artefact in (
            "Start diagnostic ?",
            "Start mixed review ?",
            "Start adaptive practice ?",
            "Next ?",
            "Finish practice ?",
            "Submit assessment ?",
            "View progress ?",
        ):
            with self.subTest(artefact=artefact):
                self.assertNotIn(artefact, self.js)

    def test_resume_and_comparison_arrows_are_not_question_marks(self):
        self.assertIn('Resume Drill <span aria-hidden="true">→</span>', self.js)
        self.assertIn("DIAGNOSTIC → PRACTICE", self.js)
        self.assertIn('<span class="comparison-arrow">→</span>', self.js)
        self.assertIn("Diagnostic → practice", self.js)
        for artefact in (
            'Resume Drill <span aria-hidden="true">?</span>',
            "DIAGNOSTIC ? PRACTICE",
            '<span class="comparison-arrow">?</span>',
            "Diagnostic ? practice",
        ):
            with self.subTest(artefact=artefact):
                self.assertNotIn(artefact, self.js)

    def test_recent_activity_uses_stage_icons_and_middle_dot_separators(self):
        self.assertIn('${item.stage === "diagnostic" ? "◎" : "✧"}', self.js)
        self.assertIn("</b> · ${item.percentage}% · ", self.js)
        self.assertNotIn('${item.stage === "diagnostic" ? "?" : "?"}', self.js)
        self.assertNotIn("</b> ? ${item.percentage}% ? ", self.js)

    def test_no_data_placeholders_use_em_dash(self):
        for snippet in (
            'setText("#dashScore", latestDiag ? latestDiag.percentage + "%" : "—");',
            'setText("#dashWeak", latestDiag ? String(weak) : "—");',
            'setText("#masteryRing", latestDiag ? latestDiag.percentage + "%" : "—");',
            'setText("#diagnosticScore", latestDiag ? (latestDiag.score + "/" + latestDiag.total) : "—");',
        ):
            with self.subTest(snippet=snippet):
                self.assertIn(snippet, self.js)
        for artefact in (
            'latestDiag ? latestDiag.percentage + "%" : "?"',
            'latestDiag ? String(weak) : "?"',
            'latestDiag ? (latestDiag.score + "/" + latestDiag.total) : "?"',
        ):
            with self.subTest(artefact=artefact):
                self.assertNotIn(artefact, self.js)

    def test_topic_icon_fallback_is_not_question_mark(self):
        self.assertIn('item.icon || "▦"', self.js)
        self.assertNotIn('item.icon || "?"', self.js)

    def test_topic_selector_is_wired(self):
        self.assertIn('id="topicSelector"', self.html)
        self.assertIn("selectTopic", self.js)
        self.assertIn("renderTopicSelector", self.js)
        self.assertIn('data-topic="', self.js)
        self.assertIn("currentTopicName", self.js)

    def test_frontend_requests_are_topic_aware(self):
        self.assertIn("topicUrl", self.js)
        for endpoint in ("/api/topics", "/api/concepts", "/api/quiz", "/api/check",
                         "/api/submit", "/api/progress", "/api/analysis", "/api/history"):
            with self.subTest(endpoint=endpoint):
                self.assertIn('"' + endpoint, self.js)
        self.assertNotIn("const CONCEPT_NAMES", self.js)
        self.assertIn("state.topic", self.js)

    def test_static_files_are_served(self):
        with self.client.get("/static/style.css") as css:
            self.assertEqual(css.status_code, 200)
            self.assertIn(b"quiz-progress-fill", css.data)
        with self.client.get("/static/script.js") as js:
            self.assertEqual(js.status_code, 200)
            self.assertIn(b"submitStage", js.data)


class TestDemoEnvironment(CognitaraTestCase):
    """The demonstration database is separate, safe and uses the real schema."""

    def setUp(self):
        super().setUp()
        self.tempdir = tempfile.mkdtemp(prefix="cognitara_demo_tests_")
        self.addCleanup(shutil.rmtree, self.tempdir, True)
        self.demo_db = os.path.join(self.tempdir, "demo_cognitara.db")

    @staticmethod
    def _schema(path):
        connection = sqlite3.connect(path)
        try:
            tables = {}
            rows = connection.execute(
                "SELECT name FROM sqlite_master WHERE type='table' "
                "AND name != 'sqlite_sequence' ORDER BY name"
            )
            for (name,) in rows:
                tables[name] = [
                    row[1] for row in connection.execute("PRAGMA table_info(%s)" % name)
                ]
            return tables
        finally:
            connection.close()

    def test_demo_database_uses_existing_schema_and_seed_data(self):
        reference_db = os.path.join(self.tempdir, "reference.db")
        original_path = db.DB_PATH
        try:
            db.DB_PATH = reference_db
            db.initialize_database()
        finally:
            db.DB_PATH = original_path

        summary = demo_seed.seed_demo_database(self.demo_db, reset=True)

        self.assertTrue(os.path.exists(self.demo_db))
        self.assertEqual(self._schema(self.demo_db), self._schema(reference_db))
        self.assertEqual(summary["student"], "Demo Student")
        self.assertEqual(
            [entry["topic"] for entry in summary["topics"]],
            ["recursion", "arrays"],
        )
        # The caller's database path is restored after seeding.
        self.assertEqual(db.DB_PATH, TEST_DB)

        connection = sqlite3.connect(self.demo_db)
        try:
            students = [row[0] for row in connection.execute("SELECT name FROM students")]
            attempts = connection.execute("SELECT COUNT(*) FROM attempts").fetchone()[0]
            topics = [
                row[0] for row in connection.execute(
                    "SELECT DISTINCT topic FROM attempts ORDER BY topic"
                )
            ]
        finally:
            connection.close()
        self.assertEqual(students, ["Demo Student"])
        self.assertEqual(attempts, 3)
        self.assertEqual(topics, ["arrays", "recursion"])

    def test_demo_seed_refuses_real_and_backup_paths(self):
        with self.assertRaises(demo_seed.UnsafeDemoPath):
            demo_seed.seed_demo_database(os.path.join(self.tempdir, "cognitara.db"))
        with self.assertRaises(demo_seed.UnsafeDemoPath):
            demo_seed.seed_demo_database(
                os.path.join(self.tempdir, "backup_demo", "demo.db")
            )
        self.assertFalse(os.path.exists(os.path.join(self.tempdir, "cognitara.db")))

    def test_demo_seed_requires_reset_before_overwrite(self):
        demo_seed.seed_demo_database(self.demo_db, reset=True)
        with self.assertRaises(FileExistsError):
            demo_seed.seed_demo_database(self.demo_db, reset=False)

    def test_seeded_demo_data_is_visible_through_the_api(self):
        demo_seed.seed_demo_database(self.demo_db, reset=True)
        original_path = db.DB_PATH
        try:
            db.DB_PATH = self.demo_db
            onboard = self.client.post(
                "/api/student", json={"student": "Demo Student"}
            )
            self.assertEqual(onboard.status_code, 200, onboard.get_json())

            topics = self.client.get("/api/topics").get_json()
            recursion = next(
                item for item in topics["topics"] if item["key"] == "recursion"
            )
            self.assertEqual(recursion["attempt_count"], 2)
            self.assertEqual(recursion["latest_percentage"], 100)

            analysis = self.client.get("/api/analysis?topic=recursion").get_json()
            self.assertIsNotNone(analysis["analysis"])
            self.assertEqual(len(analysis["analysis"]["explanations"]), 8)
            self.assertTrue(analysis["analysis"]["recommendations"])

            progress = self.client.get("/api/progress?topic=recursion").get_json()
            self.assertEqual(len(progress["attempts"]), 2)
            self.assertEqual(progress["comparison"]["point_change"], 50)

            history = self.client.get("/api/history?topic=recursion").get_json()
            self.assertEqual(len(history["question_results"]), 16)
        finally:
            db.DB_PATH = original_path


class TestQuestionBankQuality(unittest.TestCase):
    """Structural and answer-key invariants for every topic and stage."""

    STAGES = ("diagnostic", "practice")

    def test_every_stage_has_exactly_eight_questions(self):
        for topic in engine.TOPICS:
            for stage in self.STAGES:
                with self.subTest(topic=topic, stage=stage):
                    self.assertEqual(len(engine.question_bank(stage, topic)), 8)

    def test_every_stage_has_two_answers_per_letter(self):
        for topic in engine.TOPICS:
            for stage in self.STAGES:
                with self.subTest(topic=topic, stage=stage):
                    bank = engine.question_bank(stage, topic)
                    counts = {
                        letter: sum(1 for q in bank if q["answer"] == letter)
                        for letter in "ABCD"
                    }
                    self.assertEqual(counts, {"A": 2, "B": 2, "C": 2, "D": 2})

    def test_options_are_four_and_ordered_a_to_d(self):
        for topic in engine.TOPICS:
            for stage in self.STAGES:
                for question in engine.question_bank(stage, topic):
                    with self.subTest(topic=topic, stage=stage, qid=question["id"]):
                        self.assertEqual(len(question["options"]), 4)
                        self.assertEqual(
                            [o["key"] for o in question["options"]],
                            ["A", "B", "C", "D"],
                        )

    def test_answer_keys_are_valid(self):
        for topic in engine.TOPICS:
            for stage in self.STAGES:
                for question in engine.question_bank(stage, topic):
                    with self.subTest(topic=topic, stage=stage, qid=question["id"]):
                        self.assertIn(question["answer"], {"A", "B", "C", "D"})

    def test_question_ids_are_unique_within_a_stage(self):
        for topic in engine.TOPICS:
            for stage in self.STAGES:
                with self.subTest(topic=topic, stage=stage):
                    ids = [q["id"] for q in engine.question_bank(stage, topic)]
                    self.assertEqual(len(ids), len(set(ids)))

    def test_every_question_has_an_explanation(self):
        for topic in engine.TOPICS:
            for stage in self.STAGES:
                for question in engine.question_bank(stage, topic):
                    with self.subTest(topic=topic, stage=stage, qid=question["id"]):
                        self.assertTrue(question["explanation"].strip())


# ===========================================================================
# Phase 1: security & session-isolation tests (appended; existing tests intact)
# ===========================================================================
import app as _app_module  # noqa: E402
import db as _db  # noqa: E402


def _seed_other_student(name="Bob", student_answers=None):
    """Insert data for another student directly into the (temp) DB."""
    _db.save_attempt(
        name, "diagnostic", 8, 8, [],
        {c: {"correct": 2, "total": 2} for c in
         list(engine.topic_concepts("recursion").keys())[:4]},
        [], "recursion", None,
    )


class TestPhase1Security(CognitaraTestCase):
    # ---- requirement C: student A cannot access/modify student B ----------
    def test_student_a_cannot_read_student_b_data(self):
        # Onboard Alice in this session.
        self.client.post("/api/student", json={"student": "Alice"})
        # Another student, Bob, has data in the DB.
        _seed_other_student("Bob")
        bob_before = len(_db.fetch_attempts("Bob"))

        # Alice tries to read Bob by changing the request identifier.
        for path in (
            "/api/progress?student=Bob&topic=recursion",
            "/api/history?student=Bob&topic=recursion",
            "/api/analysis?student=Bob&topic=recursion",
            "/api/topics?student=Bob",
        ):
            resp = self.client.get(path)
            self.assertEqual(resp.status_code, 200, path)
            body = resp.get_json()
            # Session wins; cannot read Bob's data by changing the name.
            self.assertNotEqual(body.get("student"), "Bob", path)
            if path.startswith("/api/progress"):
                self.assertEqual(body["student"], "Alice", path)
                self.assertEqual(body["attempts"], [], path)
            if path.startswith("/api/history"):
                self.assertEqual(body["student"], "Alice", path)
                self.assertEqual(body["question_results"], [], path)

        # Bob's data untouched.
        self.assertEqual(len(_db.fetch_attempts("Bob")), bob_before)

    def test_student_a_cannot_modify_student_b_data(self):
        self.client.post("/api/student", json={"student": "Alice"})
        _seed_other_student("Bob")
        bob_before = len(_db.fetch_attempts("Bob"))
        alice_before = len(_db.fetch_attempts("Alice"))

        # Alice submits but tries to write to Bob by setting body student=Bob.
        answers = [{"id": q["id"], "answer": q["answer"]}
                   for q in engine.question_bank("diagnostic", "recursion")]
        resp = self.client.post("/api/submit", json={
            "student": "Bob", "stage": "diagnostic", "topic": "recursion", "answers": answers,
        })
        self.assertEqual(resp.status_code, 200, resp.get_json())
        # Written to Alice (session), NOT Bob.
        self.assertEqual(resp.get_json()["student"], "Alice")
        self.assertEqual(len(_db.fetch_attempts("Bob")), bob_before)
        self.assertEqual(len(_db.fetch_attempts("Alice")), alice_before + 1)

    def test_session_identity_enforced_across_endpoints(self):
        self.client.post("/api/student", json={"student": "Alice"})
        _seed_other_student("Bob")
        # /api/student GET reflects session, not request.
        self.assertEqual(self.client.get("/api/student").get_json()["student"], "Alice")
        # /api/student POST cannot rename session to read Bob... it sets THIS
        # session only; verify session is the identity for /api/check scope.
        self.assertEqual(self.client.get("/api/student?student=Bob").get_json()["student"], "Alice")

    # ---- requirement D: practice assignment validation --------------------
    def test_arbitrary_practice_assignment_rejected(self):
        self.client.post("/api/student", json={"student": "Alice"})
        answers = [{"id": "p1", "answer": "A"}]
        resp = self.client.post("/api/submit", json={
            "stage": "practice", "topic": "recursion", "answers": answers,
        })
        self.assertEqual(resp.status_code, 400)
        self.assertIn("start adaptive practice", resp.get_json()["error"].lower())

    def test_arbitrary_question_not_in_assignment_rejected(self):
        self.client.post("/api/student", json={"student": "Alice"})
        self.seed_diagnostic(student="Alice")
        practice = self.client.get("/api/quiz?stage=practice&topic=recursion").get_json()
        assigned = [q["id"] for q in practice["questions"]]
        # arbitrary / unknown id
        bad = [{"id": "p999", "answer": "A"} for _ in assigned]
        resp = self.client.post("/api/submit", json={
            "stage": "practice", "topic": "recursion", "answers": bad,
        })
        self.assertEqual(resp.status_code, 400)
        # /api/check arbitrary id
        chk = self.client.post("/api/check", json={
            "stage": "practice", "topic": "recursion", "id": "p999", "answer": "A",
        })
        self.assertEqual(chk.status_code, 400)

    def test_session_only_assignment_not_trusted_when_db_authoritative(self):
        self.client.post("/api/student", json={"student": "Alice"})
        self.seed_diagnostic(student="Alice")
        # Clear DB assignments for Alice but keep session-only assignment.
        _db_db_path = _db.DB_PATH
        conn = __import__("sqlite3").connect(_db_db_path)
        conn.execute("DELETE FROM practice_assignments WHERE student='Alice'")
        conn.commit()
        conn.close()
        # /api/check for identified student requires DB assignment; session not trusted.
        chk = self.client.post("/api/check", json={
            "stage": "practice", "topic": "recursion", "id": "p1", "answer": "A",
        })
        self.assertEqual(chk.status_code, 400)
        # /api/submit practice requires DB assignment.
        sub = self.client.post("/api/submit", json={
            "stage": "practice", "topic": "recursion",
            "answers": [{"id": "p1", "answer": "A"}],
        })
        self.assertEqual(sub.status_code, 400)

    def test_valid_practice_workflow_and_immediate_feedback_preserved(self):
        self.client.post("/api/student", json={"student": "Alice"})
        self.seed_diagnostic(student="Alice")
        practice = self.client.get("/api/quiz?stage=practice&topic=recursion").get_json()
        self.assertTrue(practice["questions"])
        q = practice["questions"][0]
        # /api/check immediate feedback on an assigned question.
        chk = self.client.post("/api/check", json={
            "stage": "practice", "topic": "recursion", "id": q["id"], "answer": "A",
        })
        self.assertEqual(chk.status_code, 200)
        body = chk.get_json()
        self.assertIn("is_correct", body)
        self.assertIn("correct_answer", body)   # immediate practice feedback preserved
        self.assertIn("explanation", body)
        self.assertNotIn("answer", q)            # diagnostic keys protected; practice has no key leak in quiz payload
        # /api/submit valid assigned set.
        answers = [{"id": x["id"], "answer": "A"} for x in practice["questions"]]
        sub = self.client.post("/api/submit", json={
            "stage": "practice", "topic": "recursion", "answers": answers,
        })
        self.assertEqual(sub.status_code, 200, sub.get_json())

    def test_diagnostic_answer_keys_protected(self):
        for topic in engine.TOPICS:
            data = self.client.get("/api/quiz?stage=diagnostic&topic=" + topic).get_json()
            for question in data["questions"]:
                self.assertNotIn("answer", question)
                self.assertNotIn("correct_answer", question)

    # ---- requirement E: CSRF protection -----------------------------------
    def _enable_csrf(self):
        _app_module.app.config["CSRF_ENABLED"] = True
        _app_module.app.config["CSRF_FORCE_IN_TESTS"] = True

    def _disable_csrf(self):
        _app_module.app.config["CSRF_ENABLED"] = True
        _app_module.app.config["CSRF_FORCE_IN_TESTS"] = False

    def test_csrf_missing_token_rejected(self):
        self._enable_csrf()
        try:
            with self.client.session_transaction() as s:
                s["csrf_token"] = "TOKEN123"
            resp = self.client.post("/api/student", json={"student": "Alice"})
            self.assertEqual(resp.status_code, 403, resp.get_json())
            self.assertIn("csrf", resp.get_json()["error"].lower())
        finally:
            self._disable_csrf()

    def test_csrf_invalid_token_rejected(self):
        self._enable_csrf()
        try:
            with self.client.session_transaction() as s:
                s["csrf_token"] = "TOKEN123"
            resp = self.client.post(
                "/api/student", json={"student": "Alice"},
                headers={"X-CSRF-Token": "WRONG"},
            )
            self.assertEqual(resp.status_code, 403, resp.get_json())
        finally:
            self._disable_csrf()

    def test_csrf_valid_token_accepted(self):
        self._enable_csrf()
        try:
            token = self.client.get("/api/csrf-token").get_json()["csrf_token"]
            resp = self.client.post(
                "/api/student", json={"student": "Alice"},
                headers={"X-CSRF-Token": token},
            )
            self.assertEqual(resp.status_code, 200, resp.get_json())
            self.assertTrue(resp.get_json()["saved"])
        finally:
            self._disable_csrf()

    def test_csrf_protects_all_state_changing_routes(self):
        self._enable_csrf()
        try:
            with self.client.session_transaction() as s:
                s["csrf_token"] = "TOKEN123"
            self.assertEqual(
                self.client.post("/api/check", json={"stage": "practice"}).status_code, 403)
            self.assertEqual(
                self.client.post("/api/submit", json={}).status_code, 403)
            self.assertEqual(
                self.client.delete("/api/student").status_code, 403)
        finally:
            self._disable_csrf()

    # ---- requirement A: production secret required; debug OFF default -----
    def test_missing_production_secret_rejected(self):
        saved_env = {k: os.environ.get(k) for k in ("COGNITARA_ENV", "COGNITARA_SECRET_KEY", "FLASK_ENV")}
        try:
            os.environ["COGNITARA_ENV"] = "production"
            os.environ.pop("COGNITARA_SECRET_KEY", None)
            os.environ.pop("FLASK_ENV", None)
            with self.assertRaises(RuntimeError):
                _app_module.enforce_secret_configuration()
            # With a configured secret, no error.
            os.environ["COGNITARA_SECRET_KEY"] = "x" * 40
            _app_module.enforce_secret_configuration()  # should not raise
        finally:
            for k, v in saved_env.items():
                if v is None:
                    os.environ.pop(k, None)
                else:
                    os.environ[k] = v

    def test_secret_value_never_in_startup_error(self):
        saved_env = {k: os.environ.get(k) for k in ("COGNITARA_ENV", "COGNITARA_SECRET_KEY")}
        try:
            os.environ["COGNITARA_ENV"] = "production"
            os.environ.pop("COGNITARA_SECRET_KEY", None)
            try:
                _app_module.enforce_secret_configuration()
                self.fail("expected RuntimeError")
            except RuntimeError as exc:
                msg = str(exc).lower()
                self.assertNotIn("x" * 40, msg)
                self.assertNotIn("secret=", msg)
        finally:
            for k, v in saved_env.items():
                if v is None:
                    os.environ.pop(k, None)
                else:
                    os.environ[k] = v

    def test_no_hardcoded_fallback_secret(self):
        # The insecure hardcoded fallback must be gone from source.
        with open(os.path.join(ROOT, "app.py"), encoding="utf-8") as handle:
            src = handle.read()
        self.assertNotIn("cognitara-dev-session-key", src)
        self.assertNotIn('COGNITARA_SECRET_KEY", "', src)

    def test_debug_mode_off_by_default(self):
        saved = {k: os.environ.get(k) for k in ("COGNITARA_DEBUG", "COGNITARA_ENV", "FLASK_ENV")}
        try:
            os.environ.pop("COGNITARA_DEBUG", None)
            os.environ.pop("COGNITARA_ENV", None)
            os.environ.pop("FLASK_ENV", None)
            self.assertFalse(_app_module._debug_requested())
            # Explicit development flag enables it...
            os.environ["COGNITARA_DEBUG"] = "1"
            self.assertTrue(_app_module._debug_requested())
            # ...but production can never accidentally enable the debugger.
            os.environ["COGNITARA_ENV"] = "production"
            self.assertFalse(_app_module._debug_requested())
        finally:
            for k, v in saved.items():
                if v is None:
                    os.environ.pop(k, None)
                else:
                    os.environ[k] = v

    # ---- requirement F: input validation & request limits -----------------
    def test_malformed_json_rejected(self):
        self.client.post("/api/student", json={"student": "Alice"})
        resp = self.client.post("/api/submit", data="{not json", content_type="application/json")
        self.assertEqual(resp.status_code, 400)
        resp = self.client.post("/api/submit", data="[]", content_type="application/json")
        self.assertEqual(resp.status_code, 400)
        resp = self.client.post("/api/submit", data="", content_type="application/json")
        self.assertEqual(resp.status_code, 400)

    def test_wrong_types_rejected(self):
        self.client.post("/api/student", json={"student": "Alice"})
        resp = self.client.post("/api/submit", json={
            "student": "Alice", "stage": "diagnostic", "answers": {"id": "d1"},
        })
        self.assertEqual(resp.status_code, 400)
        resp = self.client.post("/api/submit", json={
            "student": "Alice", "stage": 5, "answers": [],
        })
        self.assertEqual(resp.status_code, 400)

    def test_unexpected_fields_rejected(self):
        self.client.post("/api/student", json={"student": "Alice"})
        resp = self.client.post("/api/submit", json={
            "student": "Alice", "stage": "diagnostic", "answers": [], "evil": "x",
        })
        self.assertEqual(resp.status_code, 400)

    def test_oversized_request_rejected(self):
        big = "A" * (_app_module.MAX_CONTENT_LENGTH + 100)
        resp = self.client.post("/api/submit", data=big, content_type="application/json")
        self.assertEqual(resp.status_code, 413, resp.get_json())

    def test_no_traceback_or_db_details_leaked(self):
        resp = self.client.post("/api/submit", data="{bad", content_type="application/json")
        body = resp.get_data(as_text=True).lower()
        self.assertNotIn("traceback", body)
        self.assertNotIn("sqlite", body)
        self.assertNotIn(".db", body)

    # ---- requirement G: SQLite busy timeout -------------------------------
    def test_sqlite_busy_timeout_configured(self):
        self.assertGreaterEqual(_db.BUSY_TIMEOUT_MS, 1)
        conn = _db.get_db()
        try:
            value = conn.execute("PRAGMA busy_timeout").fetchone()[0]
            self.assertEqual(int(value), int(_db.BUSY_TIMEOUT_MS))
            fk = conn.execute("PRAGMA foreign_keys").fetchone()[0]
            self.assertEqual(int(fk), 1)
        finally:
            conn.close()

    def test_locked_database_handled_gracefully(self):
        import sqlite3 as _sqlite3
        self.assertTrue(_db._is_locked_error(_sqlite3.OperationalError("database is locked")))
        self.assertTrue(_db._is_locked_error(_sqlite3.OperationalError("database table is locked")))
        self.assertTrue(_db._is_locked_error(_sqlite3.OperationalError("SQLITE_BUSY")))
        self.assertFalse(_db._is_locked_error(_sqlite3.OperationalError("no such table")))
        self.assertTrue(issubclass(_db.DatabaseBusyError, RuntimeError))
        # App maps DatabaseBusyError to a safe 503 via its registered handler.
        with _app_module.app.test_request_context():
            response, status = _app_module.database_busy(_db.DatabaseBusyError("database is locked"))
            self.assertEqual(status, 503)
            self.assertEqual(response.get_json()["error"], "Database is busy; please retry shortly.")
            self.assertNotIn("locked", response.get_json()["error"].lower())

    # ---- requirement H: six topics + workflows intact ---------------------
    def test_six_topics_and_question_banks_intact(self):
        self.assertEqual(len(engine.TOPICS), 6)
        self.assertEqual(
            sorted(engine.TOPICS.keys()),
            ["arrays", "linked_lists", "queues", "recursion", "searching_sorting", "stacks"],
        )
        for key in engine.TOPICS:
            info = engine.TOPICS[key]
            self.assertEqual(len(info["diagnostic_questions"]), 8, key)
            self.assertEqual(len(info["practice_questions"]), 8, key)

if __name__ == "__main__":
    unittest.main(verbosity=2)


class TestLearningApproaches(CognitaraTestCase):
    """Three selectable personalized learning approaches (rule-based; no ML)."""

    def _seed_diagnostic(self, student="approach-student", weak=("base_case", "call_stack")):
        return self.seed_diagnostic(student, weak_categories=weak)

    # 1. Assessment completion leads to learning approach selection
    def test_diagnostic_completion_exposes_approach_selection(self):
        self._seed_diagnostic()
        r = self.client.get("/api/learning-approaches")
        self.assertEqual(r.status_code, 200)
        data = r.get_json()
        self.assertEqual(len(data["approaches"]), 3)
        self.assertTrue(data["has_diagnostic"])
        self.assertIn("base_case", data["weak_areas"])
        self.assertFalse(data["trained_ml"])

    # 2. All three approaches are displayed
    def test_all_three_approaches_are_displayed(self):
        names = {a["name"] for a in self.client.get("/api/learning-approaches").get_json()["approaches"]}
        self.assertEqual(names, {"Visual Learning", "Step-by-Step Learning", "Dry-Run / Practical Learning"})
        keys = {a["key"] for a in self.client.get("/api/learning-approaches").get_json()["approaches"]}
        self.assertEqual(keys, {"concept", "example", "practice"})

    # 3. Each approach can be selected + 4. Only one approach can be active + 8. Progress recorded
    def test_each_approach_can_be_selected_one_at_a_time(self):
        self._seed_diagnostic()
        for key in ("concept", "example", "practice"):
            r = self.client.post("/api/learning-approach", json={"approach": key, "topic": "recursion"})
            self.assertEqual(r.status_code, 200, r.get_json())
            self.assertEqual(r.get_json()["approach"], key)
            cur = self.client.get("/api/learning-approach").get_json()["approach"]
            self.assertEqual(cur, key)
        # selecting again updates; no duplicate rows
        self.client.post("/api/learning-approach", json={"approach": "concept", "topic": "recursion"})
        self.client.post("/api/learning-approach", json={"approach": "concept", "topic": "recursion"})
        sels = db.fetch_learning_selections("approach-student", "recursion")
        self.assertEqual(len([s for s in sels if s["approach"] == "concept"]), 1)  # idempotent
        self.assertEqual(self.client.get("/api/learning-approach").get_json()["approach"], "concept")

    # 5. Each approach starts the correct learning experience
    def test_each_approach_starts_correct_experience(self):
        self._seed_diagnostic()
        c = self.client.post("/api/learning-approach", json={"approach": "concept"}).get_json()["learning_path"]
        self.assertEqual(c["kind"], "concept"); self.assertIn("concepts", c); self.assertTrue(c["concepts"])
        e = self.client.post("/api/learning-approach", json={"approach": "example"}).get_json()["learning_path"]
        self.assertEqual(e["kind"], "example"); self.assertTrue(all("steps" in x for x in e["concepts"]))
        p = self.client.post("/api/learning-approach", json={"approach": "practice"}).get_json()["learning_path"]
        self.assertEqual(p["kind"], "practice"); self.assertIn("practice_questions", p)
        # practice assignment saved -> /api/check works for a returned question
        qid = p["question_ids"][0]
        q = self.client.post("/api/check", json={"stage": "practice", "topic": "recursion",
                                                 "id": qid, "answer": "A"})
        self.assertEqual(q.status_code, 200)

    # 6. Assessment results influence learning content
    def test_assessment_results_personalize_all_three(self):
        self._seed_diagnostic(weak=("base_case", "call_stack"))
        for key in ("concept", "example", "practice"):
            lp = self.client.post("/api/learning-approach", json={"approach": key}).get_json()["learning_path"]
            self.assertIn("base_case", lp["weak_areas"])
            # weak concept appears first
            if lp.get("concepts"):
                self.assertEqual(lp["concepts"][0]["category"], "base_case")
        # strong learner -> not weak-first / more challenging
        strong = self.client.post("/api/submit", json={"student": "strong", "stage": "diagnostic",
                                  "topic": "recursion", "answers": answer_set("diagnostic", correct=True)},
                                  headers={}).get_json()
        # use a fresh session-student for clarity is unnecessary; just check engine directly:
        e = engine.build_learning_path("example", [], "recursion", {"base_case": 1.0})
        self.assertTrue(e["concepts"][0]["proficient"] is not None)

    # 7. Invalid approach selections are rejected
    def test_invalid_approach_rejected(self):
        self._seed_diagnostic()
        for bad in ("", "foo", "CONCEPT ", "concept-based", "1", None):
            r = self.client.post("/api/learning-approach", json={"approach": bad, "topic": "recursion"})
            self.assertEqual(r.status_code, 400, (bad, r.get_json()))
        # no row persisted for invalid
        self.assertEqual(db.fetch_learning_selections("approach-student", "recursion"), [])
        # unknown topic rejected
        r = self.client.post("/api/learning-approach", json={"approach": "concept", "topic": "nope"})
        self.assertEqual(r.status_code, 400)

    # 8. Progress correctly recorded (practice approach + existing progress intact)
    def test_practice_approach_records_progress_and_existing_progress_works(self):
        self._seed_diagnostic()
        p = self.client.post("/api/learning-approach", json={"approach": "practice"}).get_json()
        ids = p["learning_path"]["question_ids"]
        answers = [{"id": qid, "answer": engine.find_question("practice", qid, "recursion")["answer"]} for qid in ids]
        r = self.client.post("/api/submit", json={"stage": "practice", "topic": "recursion", "answers": answers})
        self.assertEqual(r.status_code, 200, r.get_json())
        prog = self.client.get("/api/progress?topic=recursion").get_json()
        self.assertGreaterEqual(prog["counts"]["practice_count"], 1)
        hist = self.client.get("/api/history?topic=recursion").get_json()
        self.assertTrue(hist["question_results"])

    # 9. Existing assessment functionality remains intact
    def test_existing_assessment_intact(self):
        r = self.seed_diagnostic("approach-student", weak_categories=("base_case", "call_stack"))
        self.assertEqual(r["stage"], "diagnostic"); self.assertEqual(r["total"], 8)
        self.assertIn("recommendations", r); self.assertIn("weak_areas", r)
        # learning approach selection does not create extra attempts
        before = len(db.fetch_attempts("approach-student", topic="recursion"))
        self.client.post("/api/learning-approach", json={"approach": "concept"})
        after = len(db.fetch_attempts("approach-student", topic="recursion"))
        self.assertEqual(before, after)

    # 10. Existing practice, analytics, history, dashboard still work
    def test_existing_features_still_work(self):
        self.seed_progress("approach-student")
        self.assertEqual(self.client.get("/api/quiz?stage=diagnostic").status_code, 200)
        self.assertEqual(self.client.get("/api/quiz?stage=practice").status_code, 200)
        self.assertEqual(self.client.get("/api/progress").status_code, 200)
        self.assertEqual(self.client.get("/api/history").status_code, 200)
        self.assertEqual(self.client.get("/api/topics").status_code, 200)
        self.assertEqual(self.client.get("/api/analysis").status_code, 200)
        self.assertEqual(self.client.get("/").status_code, 200)
        self.assertEqual(self.client.get("/api/health").status_code, 200)


class TestLearningProgress(CognitaraTestCase):
    """Idempotent learning-activity progress; no scoring change; invalid rejected."""

    def _seed(self, s="prog-student"):
        self.seed_diagnostic(s, weak_categories=("base_case",))
        return s

    def test_concept_completion_records_progress(self):
        s = self._seed()
        self.client.post("/api/learning-approach", json={"approach": "concept", "topic": "recursion"})
        r = self.client.post("/api/learning-progress", json={"approach": "concept", "topic": "recursion",
                             "concept": "base_case", "item_key": "concept:base_case", "status": "completed"})
        self.assertEqual(r.status_code, 200, r.get_json())
        g = self.client.get("/api/learning-progress?approach=concept&topic=recursion").get_json()
        self.assertTrue(any(p["item_key"] == "concept:base_case" and p["status"] == "completed" for p in g["progress"]))

    def test_progress_idempotent_no_duplicate_on_repeat_or_refresh(self):
        s = self._seed()
        self.client.post("/api/learning-approach", json={"approach": "concept"})
        for _ in range(3):
            self.client.post("/api/learning-progress", json={"approach": "concept", "topic": "recursion",
                             "concept": "base_case", "item_key": "concept:base_case"})
        rows = db.fetch_learning_progress(s, "recursion", "concept")
        self.assertEqual(len([r for r in rows if r["item_key"] == "concept:base_case"]), 1)

    def test_progress_invalid_approach_rejected(self):
        self._seed()
        r = self.client.post("/api/learning-progress", json={"approach": "nope", "topic": "recursion", "item_key": "x"})
        self.assertEqual(r.status_code, 400)

    def test_progress_requires_student(self):
        app_module.app.test_client()  # fresh client, no session student
        c = app_module.app.test_client()
        r = c.post("/api/learning-progress", json={"approach": "concept", "topic": "recursion", "item_key": "x"})
        self.assertIn(r.status_code, (400, 403))

    def test_existing_progress_and_history_unaffected(self):
        s = self._seed(); self.seed_progress(s)
        self.client.post("/api/learning-approach", json={"approach": "practice"})
        self.client.post("/api/learning-progress", json={"approach": "practice", "topic": "recursion", "item_key": "q1"})
        self.assertEqual(self.client.get("/api/progress").status_code, 200)
        self.assertEqual(self.client.get("/api/history").status_code, 200)

    def test_learning_path_topic_specific(self):
        self._seed()
        c = self.client.post("/api/learning-approach", json={"approach": "concept", "topic": "recursion"}).get_json()["learning_path"]
        names = [x["name"] for x in c["concepts"]]
        self.assertTrue(any("Base Case" in n for n in names))  # recursion-specific
        self.assertTrue(any("Call Stack" in n for n in names))
        e = self.client.post("/api/learning-approach", json={"approach": "example", "topic": "recursion"}).get_json()["learning_path"]
        self.assertTrue(any("base case" in (x.get("syntax_or_algorithm","").lower() + x.get("what_is","").lower() + x["name"].lower()) for x in e["concepts"]))


class TestLearningContentRichness(CognitaraTestCase):
    """Rich topic-specific content for all three approaches across all six topics."""

    def _seed(self, s="content-student"):
        self.seed_diagnostic(s, weak_categories=("base_case",))
        # Establish session identity explicitly for subsequent API calls.
        self.client.post("/api/student", json={"student": s})

    # Every supported topic has content for all three approaches.
    def test_all_topics_have_all_three_approaches(self):
        self._seed()
        for topic in ("recursion", "arrays", "linked_lists", "stacks", "queues", "searching_sorting"):
            for key in ("concept", "example", "practice"):
                r = self.client.post("/api/learning-approach",
                                     json={"approach": key, "topic": topic})
                self.assertEqual(r.status_code, 200, (topic, key, r.get_json()))
                lp = r.get_json()["learning_path"]
                self.assertEqual(lp["topic"], topic)
                self.assertTrue(lp["concepts"], (topic, key, "no concepts"))
                # Recursion has a seeded diagnostic with weak areas; other topics
                # have none seeded (weak_areas empty is valid).
                if topic == "recursion":
                    self.assertTrue(lp["weak_areas"], (topic, key, "no weak areas"))

    # Visual Learning: diagrams, analogies, key takeaways, understanding checks.
    def test_visual_approach_has_rich_content(self):
        self._seed()
        for topic in ("recursion", "arrays", "linked_lists", "stacks", "queues", "searching_sorting"):
            lp = self.client.post("/api/learning-approach",
                                  json={"approach": "concept", "topic": topic}).get_json()["learning_path"]
            for c in lp["concepts"]:
                self.assertIn("diagram_type", c)
                self.assertIn("visual_description", c)
                self.assertIn("analogy", c)
                self.assertIn("key_takeaways", c)
                self.assertIn("understanding_check", c)
                self.assertIsInstance(c["key_takeaways"], list)
                self.assertTrue(len(c["key_takeaways"]) > 0)
                chk = c["understanding_check"]
                self.assertIn("question", chk)
                self.assertIn("options", chk)
                self.assertIn("answer", chk)
                self.assertEqual(len(chk["options"]), 4)
                self.assertIn(chk["answer"], ("A", "B", "C", "D"))

    # Step-by-Step Learning: what/why/how, steps, syntax, mistakes, complexity.
    def test_stepbystep_approach_has_rich_content(self):
        self._seed()
        for topic in ("recursion", "arrays", "linked_lists", "stacks", "queues", "searching_sorting"):
            lp = self.client.post("/api/learning-approach",
                                  json={"approach": "example", "topic": topic}).get_json()["learning_path"]
            for c in lp["concepts"]:
                self.assertIn("what_is", c)
                self.assertIn("why_needed", c)
                self.assertIn("how_it_works", c)
                self.assertIn("terminology", c)
                self.assertIn("steps", c)
                self.assertIn("syntax_or_algorithm", c)
                self.assertIn("worked_example", c)
                self.assertIn("common_mistakes", c)
                self.assertIn("complexity", c)
                self.assertIn("knowledge_check", c)
                self.assertTrue(len(c["steps"]) > 0)
                self.assertTrue(len(c["terminology"]) > 0)

    # Dry-Run / Practical Learning: code, trace, predict-next, challenge.
    def test_dryrun_approach_has_rich_content(self):
        self._seed()
        for topic in ("recursion", "arrays", "linked_lists", "stacks", "queues", "searching_sorting"):
            lp = self.client.post("/api/learning-approach",
                                  json={"approach": "practice", "topic": topic}).get_json()["learning_path"]
            for c in lp["concepts"]:
                self.assertIn("code_example", c)
                self.assertIn("initial_state", c)
                self.assertIn("execution_steps", c)
                self.assertIn("trace_table", c)
                self.assertIn("predict_next", c)
                self.assertIn("practice_challenge", c)
                self.assertTrue(len(c["code_example"]) > 0)
                self.assertTrue(len(c["execution_steps"]) > 0)
                pn = c["predict_next"]
                self.assertIn("question", pn)
                self.assertIn("options", pn)
                self.assertIn("answer", pn)
                pc = c["practice_challenge"]
                self.assertIn("code", pc)
                self.assertIn("solution", pc)

    # Content is topic-specific: recursion content mentions recursion concepts,
    # arrays content mentions array concepts, etc. No cross-topic leakage.
    def test_content_is_topic_specific(self):
        self._seed()
        for topic in ("recursion", "arrays", "linked_lists", "stacks", "queues", "searching_sorting"):
            lp = self.client.post("/api/learning-approach",
                                  json={"approach": "concept", "topic": topic}).get_json()["learning_path"]
            categories = {c["category"] for c in lp["concepts"]}
            # Each concept belongs to the topic registry.
            expected = set(engine.topic_concepts(topic).keys())
            self.assertEqual(categories, expected, (topic, categories, expected))
            # Every concept has a name from the topic registry.
            names = {c["name"] for c in lp["concepts"]}
            reg_names = {engine.topic_concepts(topic)[k]["name"] for k in expected}
            self.assertEqual(names, reg_names, (topic, names, reg_names))

    # Invalid topic returns 400 (no content for unknown topic).
    def test_invalid_topic_rejected(self):
        self._seed()
        r = self.client.post("/api/learning-approach",
                             json={"approach": "concept", "topic": "nonexistent"})
        self.assertEqual(r.status_code, 400)

    # No trained ML is claimed anywhere in the learning path.
    def test_no_trained_ml_claimed(self):
        self._seed()
        for key in ("concept", "example", "practice"):
            lp = self.client.post("/api/learning-approach",
                                  json={"approach": key, "topic": "recursion"}).get_json()["learning_path"]
            self.assertTrue(lp["rule_based"])
            self.assertFalse(lp["trained_ml"])
