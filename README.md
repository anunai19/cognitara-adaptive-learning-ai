# COGNITARA — Multi-topic Adaptive Learning Intervention System

COGNITARA is a Project-Based Learning (PBL) prototype that diagnoses a student's
understanding of six computer-science topics, finds weak concepts, delivers
targeted learning material, generates adaptive practice, and tracks improvement
over time.

> **Honest scope statement:** COGNITARA uses a deterministic **rule-based**
> adaptive engine. It does **not** use machine learning, deep learning,
> generative AI, or any external AI service. Every recommendation and practice
> question can be explained by a rule documented below.

---

## 1. Problem statement

Traditional learning systems give the same material and the same assessment to
every student. As a result:

- students cannot easily see which specific concepts they are missing;
- teachers cannot offer individualized interventions at scale;
- practice is often generic rather than targeted;
- improvement across attempts is rarely measured explicitly;
- a system built for one chapter cannot support a full course without being
  rewritten.

COGNITARA addresses this with a closed loop:
**diagnose → analyse → intervene → practise → measure → remember**.
The same loop now works across six topics, with each student's progress kept
separate for every topic.

## 2. Objectives

1. Evaluate knowledge in six topics with automated multiple-choice diagnostics.
2. Identify weak concepts from incorrect answers using an explicit threshold.
3. Produce personalized explanations, examples and study activities.
4. Select practice questions from weak concepts using a difficulty rule.
5. Give immediate, explainable feedback during practice without revealing
   diagnostic answer keys.
6. Compare diagnostic and practice performance, including per-concept change.
7. Persist students, attempts, question results, concept performance and
   practice assignments in SQLite without deleting earlier records.
8. Let a student switch topics while preserving topic-specific history.
9. Present all of this through a clean, responsive browser interface.

## 3. Topics and concept coverage

| Topic key | Topic | Concepts | Diagnostic | Practice |
|---|---|---:|---:|---:|
| `recursion` | Recursion | Fundamentals, Base Cases, Tracing, Call Stack | 8 | 8 |
| `arrays` | Arrays | Fundamentals, Indexing, Insert/Delete, Searching, Complexity | 8 | 8 |
| `linked_lists` | Linked Lists | Nodes, Singly Linked Lists, Traversal, Insertion, Deletion | 8 | 8 |
| `stacks` | Stacks | LIFO, Push, Pop, Peek, Applications | 8 | 8 |
| `queues` | Queues | FIFO, Enqueue, Dequeue, Front/Rear, Applications | 8 | 8 |
| `searching_sorting` | Searching and Sorting | Linear Search, Binary Search, Bubble Sort, Selection Sort, Complexity | 8 | 8 |

Every question has four options (`A`–`D`), a correct answer, a written
explanation, a difficulty level (1–3) and a concept key. Each topic bank has at
least one question for every concept in both the diagnostic and practice sets.
Recursion keeps its original question IDs `d1`–`d8` and `p1`–`p8`.

## 4. Implemented features

| Feature | Status |
|---|---|
| Multi-topic dashboard with topic selector and current-topic badge | Implemented |
| Six rule-based learning workflows on one shared engine | Implemented |
| 8-question diagnostic per topic | Implemented |
| Automatic answer evaluation and score calculation | Implemented |
| Concept-wise performance analysis | Implemented |
| Weak concept detection (below 70%) | Implemented |
| Personalized recommendations with explanation, example, code, checklist | Implemented |
| Learning plan screen with dynamically named topic concepts | Implemented |
| Adaptive practice question selection by concept + difficulty | Implemented |
| Immediate feedback during practice (`/api/check`) | Implemented |
| Server-side assignment check before practice feedback/submission | Implemented |
| Duplicate answer-set submission protection | Implemented |
| Saved diagnostic analysis restored after reload | Implemented |
| Topic-specific diagnostic → practice progress comparison | Implemented |
| Topic-specific concept-level improvement table | Implemented |
| Cross-topic topic summary cards on the dashboard | Implemented |
| Score trend chart and answer history filtered by topic | Implemented |
| SQLite persistence across server restarts | Implemented |
| Additive, versioned migration without deleting the database | Implemented |
| Input validation and JSON error handling | Implemented |
| Automated test suite (69 tests) | Implemented |
| User accounts / passwords / authentication | Not implemented (prototype) |
| Machine learning / generative AI | Not implemented (by design) |

## 5. Technology stack

- **Backend:** Python 3, Flask 3
- **Frontend:** HTML5, CSS3, vanilla JavaScript (no frontend framework, no CDN)
- **Database:** SQLite 3 via Python's built-in `sqlite3`
- **Testing:** Python `unittest` + Flask test client
- **Virtual environment:** existing `.venv` in the project folder

No new runtime dependencies were introduced. `requirements.txt` contains only
`Flask>=3.0,<4.0`.

## 6. Project structure

```
COGNITARA/
├── app.py                     Flask routes, sessions, topic resolution, APIs
├── engine.py                  Topic registry, rule engine and question banks
├── db.py                      SQLite schema, additive migration and data access
├── test.py                    Automated unittest suite (69 tests)
├── requirements.txt           Flask dependency
├── README.md                  This document
├── MULTITOPIC_REPORT.md        Final audit/implementation/verification report
├── cognitara.db               SQLite database (existing records preserved)
├── templates/
│   ├── index.html             Single-page interface, topic selector, screens
│   └── static/
│       ├── script.js          Topic-aware frontend controller
│       └── style.css          Responsive styling, topic-card design
└── backup_*/                  Timestamped backups of earlier versions
```

The backup created before this build is
`backup_before_multitopic_20261201_140207`.

## 7. Installation and execution (PowerShell)

Open PowerShell in the project folder:

```powershell
cd "C:\Users\anuna\OneDrive\Documents\COGNITARA"
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe app.py
```

Then open **http://127.0.0.1:5000** in a browser.

If port 5000 is already used by another local application, use another port:

```powershell
$env:COGNITARA_PORT = "5055"
.\.venv\Scripts\python.exe app.py
```

Then open **http://127.0.0.1:5055**.

Debug mode is on by default. To run without the reloader:

```powershell
$env:COGNITARA_DEBUG = "0"
.\.venv\Scripts\python.exe app.py
```

For a production deployment, set a real secret and use a WSGI server:

```powershell
$env:COGNITARA_SECRET_KEY = "replace-with-a-random-secret"
```

## 8. Testing

```powershell
cd "C:\Users\anuna\OneDrive\Documents\COGNITARA"
.\.venv\Scripts\python.exe -m unittest test -v
```

Alternative discovery command:

```powershell
.\.venv\Scripts\python.exe -m unittest discover -v
```

The suite uses a temporary SQLite database, so it never modifies `cognitara.db`.
It covers:

- all 55 original tests (unchanged behaviour);
- six complete topic banks and registry validation;
- topic-specific concepts, diagnostics and practice;
- invalid-topic rejection on every topic-aware endpoint;
- topic columns in persisted attempts, results, concepts and assignments;
- progress/history/analysis isolation between topics;
- cross-topic dashboard summaries;
- immediate feedback restricted to the current topic's assigned set;
- duplicate-submission protection;
- additive migration and legacy-row preservation;
- Recursion ID backward compatibility;
- topic selector and topic-aware frontend requests.

## 9. Architecture

```
Browser (index.html + script.js)
        │ topic key + answers
        ▼
Flask app.py ─── session student/topic ───► engine.py
        │                                    │
        │ topic-aware API calls              │ TOPICS registry + shared rules
        ▼                                    ▼
SQLite db.py ◄────────────────────────────────┘
        │
        └─ attempts / question_results / concept_performance /
           practice_assignments / students / schema_meta
```

### Central topic registry

`engine.py` defines one `TOPICS` dictionary. Each entry contains the topic name,
description, icon, concept dictionary, diagnostic bank and practice bank. No
topic-specific route or UI screen is duplicated: `app.py` and `script.js` read
the registry and apply the same code path to every topic.

### Backward compatibility

- Recursion remains the default topic when no `topic` is supplied.
- Original Recursion question IDs (`d1`–`d8`, `p1`–`p8`) and concept keys are
  unchanged.
- Existing API calls without `topic` still work.
- Existing database rows are labelled `recursion` by migration defaults.

## 10. Database explanation

The original `attempts` table was kept in place; no table was dropped or
recreated. Topic support and duplicate protection were added with additive,
versioned migrations only (`CREATE TABLE IF NOT EXISTS`, `ALTER TABLE ADD
COLUMN`, `CREATE INDEX IF NOT EXISTS`).

| Table | Purpose |
|---|---|
| `students` | Unique student names/identifiers |
| `attempts` | One row per diagnostic or practice submission; has `topic` and `answer_signature` |
| `question_results` | Every submitted answer with correctness and topic |
| `concept_performance` | Correct/total/percentage/weak flag per concept per attempt and topic |
| `practice_assignments` | Server-selected practice question sets tied to weak concepts and topic |
| `schema_meta` | Migration markers (`legacy_backfilled`, `multi_topic_v1`) |

Indexes created:

- `idx_attempts_student_topic`
- `idx_question_results_student_topic`
- `idx_concept_performance_student_topic`
- `idx_practice_assignments_student_topic`
- `idx_attempts_signature`

On startup, legacy rows already default to Recursion, so earlier student
records, attempts and concept summaries remain intact. Older attempts still
have no per-question answer data; the UI notes this in the answer log.
`initialize_database()` is idempotent and can be run at every server start.

`COGNITARA_DB` can point to a different database file, which is useful for tests:

```powershell
$env:COGNITARA_DB = "C:\path\to\another.db"
```

## 11. Adaptive learning algorithm (explainable, rule-based)

### Step 1 — Evaluate

Every expected question must be submitted exactly once with an option `A`–`D`.
Partial, duplicated, unknown or invalid submissions are rejected with HTTP 400.
Diagnostic questions cannot be checked individually; only assigned practice
questions can receive immediate feedback.

### Step 2 — Calculate concept accuracy

```
accuracy(concept) = correct answers in concept / questions attempted in concept
```

### Step 3 — Detect weak concepts

```
weak if accuracy(concept) < 0.70
```

Weak concepts are sorted from lowest accuracy to highest. The threshold is a
fixed constant, not learned from data.

### Step 4 — Generate intervention

Each weak concept maps to stored learning content:

- plain-language explanation;
- worked example and example code;
- key terms;
- understanding checklist;
- suggested practice activity.

### Step 5 — Select adaptive practice

- If a concept has `accuracy < 0.50`, start with **difficulty 1** questions.
- If `0.50 ≤ accuracy < 0.70`, start with **difficulty 2** questions.
- Take at most **two** questions per weak concept.
- Do not add unrelated concepts when weak concepts exist.
- If nothing is weak, serve an easier mixed review.

The selected question IDs are stored in `practice_assignments` with the topic.
The browser receives only public question data — answer keys are never sent to
the client. Practice feedback and submission require a server-side assignment
for the same student and topic.

### Step 6 — Duplicate protection

A SHA-256 signature is formed from the sorted `(question id, answer)` pairs,
stage and topic. An identical answer set submitted again within 120 seconds is
rejected with HTTP 409. The existing attempt is not deleted.

### Step 7 — Measure progress

The first diagnostic is compared with the latest practice attempt in the same
topic:

```
point change   = practice percentage − initial diagnostic percentage
relative change = point change / initial percentage × 100
```

Each concept is classified as `mastered`, `improving`, `steady`, `declined`,
`practice_pending`, or `not_assessed`.

## 12. API endpoints

All topic-aware endpoints accept an optional `topic` parameter. The default is
`recursion`.

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/` | Serve the interface |
| GET | `/api/health` | Backend status, engine mode and topic count |
| GET | `/api/topics` | Topic cards with per-student summaries |
| GET | `/api/concepts?topic=...` | Concept learning content for a topic |
| GET/POST/DELETE | `/api/student` | Manage the session student |
| GET | `/api/quiz?stage=diagnostic&topic=...` | Diagnostic questions |
| GET | `/api/quiz?stage=practice&topic=...&weak=...` | Adaptive practice questions |
| POST | `/api/check` | Immediate feedback for one assigned practice answer |
| POST | `/api/submit` | Evaluate and persist a full attempt |
| GET | `/api/progress?student=...&topic=...` | Topic attempts, comparison, concept trends, cross-topic summaries |
| GET | `/api/analysis?student=...&topic=...` | Latest saved diagnostic for the topic |
| GET | `/api/history?student=...&topic=...` | Topic-filtered question-level answer log |

Invalid topic values return HTTP 400. Unknown routes return JSON 404 and wrong
methods return JSON 405.

## 13. Demonstration workflow

1. Start the server with the commands in section 7.
2. Open the homepage and enter a student name.
3. On the dashboard, choose a topic. The current topic badge updates.
4. Open **Diagnostic**, answer all eight topic questions, and submit.
5. The analysis screen shows the score, concept bars, weak concepts and
   personalized interventions.
6. Open **Learning Plan**: weak concepts are expanded first with examples and
   code.
7. Start **Adaptive Practice**: answer each question and use **Check answer**
   for immediate feedback.
8. Finish practice to see the new score and diagnostic → practice comparison.
9. Open **Progress** for the topic trend chart and per-concept status table.
10. Open **History** for that topic's saved attempts and answer log.
11. Switch to another topic and repeat. Return to the first topic: its data is
    still there; the topic cards show the latest percentage for each one.
12. Restart Flask and reload the page: attempts are still read from SQLite.

## 14. Verification performed

- `python -m unittest test -v` → **69 tests, all passing**.
- `python -m unittest discover -v` → **69 tests, all passing**.
- `python -m py_compile app.py db.py engine.py test.py` → clean.
- Live HTTP journey against a running Flask server on port 5057 covering
  health, topics, student entry, topic switching, diagnostics, concepts,
  adaptive practice, immediate feedback, progress, history, analysis restore,
  invalid topics and duplicate submission.
- Real `cognitara.db` checked with `PRAGMA integrity_check` before and after
  migration; original student/attempt counts preserved.
- Browser-based checks covered topic selection, a full diagnostic, analysis,
  learning plan, practice feedback, progress, history and topic switching with
  no JavaScript console errors. Visual claims are limited to DOM/snapshot
  verification.

See `MULTITOPIC_REPORT.md` for exact command output summaries and a viva
question bank.

## 15. Current limitations

- Eight diagnostic and eight practice questions per topic are a small bank;
  broader coverage would need a database-backed question model.
- No authentication; student identity is a name stored in browser localStorage
  and a Flask session cookie.
- The Flask development server is used; a production WSGI server is advisable.
- The default session secret is for local demonstration only.
- The rule engine uses fixed thresholds and difficulty rules; it does not learn
  from data.
- Legacy attempts imported before the topic migration have concept totals but
  no per-question answer records.
- Topic names, concepts and questions are in English only.

## 16. Future enhancements (not implemented)

- Teacher dashboard with class-level, cross-topic analytics.
- Database-backed question bank with instructor editing.
- Secure login and role-based access.
- Spaced repetition scheduling.
- Export of progress reports to PDF/CSV.
- Accessibility audit and localization.
- Optional instructor-configurable adaptive rules.

## 17. Completion assessment

The application is **functional and presentation-ready for a college PBL
demonstration**. All workflow steps are implemented end to end for six topics,
the adaptive engine is explainable and honest, SQLite persistence and additive
migration are verified, and the automated suite covers both the original
single-topic behaviour and the new multi-topic system.
