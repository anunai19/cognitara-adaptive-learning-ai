# COGNITARA — Demonstration Environment

This folder can run against a **separate demo database** so a presentation never
touches real student records. The normal application and the real
`cognitara.db` are unchanged.

The demo is selected with the existing `COGNITARA_DB` environment variable that
`db.py` already supports. No application code, schema, dependency or API
contract is changed.

---

## 1. Create (or rebuild) the demo database

Run from the project folder in PowerShell:

```powershell
Set-Location "C:\Users\anuna\OneDrive\Documents\COGNITARA"
.\.venv\Scripts\python.exe demo_seed.py --reset
```

`--reset` rebuilds **only** `demo_cognitara.db` (and its SQLite sidecars). The
script refuses to run against `cognitara.db`, anything named `cognitara.db`, or
a path inside a `backup_*`/`backups` folder.

The script prints the demo student name and the exact start commands.

---

## 2. Start the app against the demo database

```powershell
Set-Location "C:\Users\anuna\OneDrive\Documents\COGNITARA"
$env:COGNITARA_ENV = "development"
$env:COGNITARA_DB = (Join-Path (Get-Location) "demo_cognitara.db")
.\.venv\Scripts\python.exe app.py
```

Then open:

```
http://127.0.0.1:5000/
```

`COGNITARA_ENV=development` is for this local machine only. It lets the app use
a git-ignored local development session secret instead of requiring a
production secret, and it keeps secure-cookie behaviour off for plain HTTP on
localhost. It does **not** enable Flask debug mode. Production configuration
and the default startup path are unchanged.

To use another port:

```powershell
$env:COGNITARA_PORT = "5050"
```

---

## 3. Demo login / onboarding

COGNITARA has no password login. Onboarding establishes the student name for
the browser session.

Enter this exact name:

```
Demo Student
```

That student owns the seeded diagnostic, practice, analysis, progress and
history data.

---

## 4. Seeded demo data

The seed uses the real rule engine (`engine.evaluate_answers`,
`engine.identify_weak_concepts`, `engine.select_practice_questions`) and the
real persistence layer (`db.save_attempt`, `db.save_practice_assignment`).

| Topic | Attempts | Result |
|---|---|---|
| Recursion | Diagnostic | 4/8 (50%); weak concepts `base_case`, `call_stack` |
| Recursion | Adaptive practice | 8/8 (100%); shows improvement vs the diagnostic |
| Arrays | Diagnostic | 5/8 (62%); weak concepts `arr_indexing`, `arr_searching`; practice pending |

This provides:

- an Analysis screen with recommendations and question explanations
- a Progress screen with a diagnostic → practice comparison
- recent activity and history rows
- a topic selector showing more than one topic
- the normal onboarding → diagnostic → analysis → practice → feedback →
  progress → history flow for live demonstration

---

## 5. Stop and clean up

Stop the server with `Ctrl+C`.

The demo database is git-ignored (`*.db`) and is not part of the application.
To rebuild it:

```powershell
.\.venv\Scripts\python.exe demo_seed.py --reset
```

To return to the normal database, clear the variable before starting:

```powershell
Remove-Item Env:COGNITARA_DB -ErrorAction SilentlyContinue
Remove-Item Env:COGNITARA_ENV -ErrorAction SilentlyContinue
.\.venv\Scripts\python.exe app.py
```

---

## 6. Safety guarantees

- `demo_seed.py` never opens `cognitara.db` for writing.
- The demo database is a separate SQLite file created with the existing
  `db.initialize_database()` schema and additive migrations.
- Real student records and backup folders are not read, modified or deleted.
- The demo student name is `Demo Student`, so records are visually distinct
  from real student names.
- No secrets are printed. In development the session secret is written to the
  git-ignored `.cognitara_dev_secret` file.
- The demo database is git-ignored; it is not committed or staged.
