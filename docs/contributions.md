# P12 team contribution guide

For exact code blocks, file locations and tests for every member, use the [member implementation guide](member-code-guide.md). The four teammates' proposed code remains in that document until they implement and commit it in their own branches.

**Deadline: 18 December 2026.** Repository: https://github.com/Manuel-heav/p12-online-exam-auto-grading. This is a working AI-assisted starting point. Each person must inspect it, make a substantive change, test it, commit from their own account, review a peer PR, and explain the work during the presentation. Bootstrap commits are not student contributions.

| Member | GitHub | Component | Issue | Demo segment |
|---|---|---|---|---|
| Bemnet | [@BeimnetTadesse](https://github.com/BeimnetTadesse) | Authentication and roles | [#1](https://github.com/Manuel-heav/p12-online-exam-auto-grading/issues/1) | Register, login, role boundary |
| Amanuel Melkamu | [@Amanmelk12](https://github.com/Amanmelk12) | Question Bank | [#2](https://github.com/Manuel-heav/p12-online-exam-auto-grading/issues/2) | Question entry and contract |
| Alazar Zemene | [@alazem](https://github.com/alazem) | Exam Scheduler and Attempts | [#3](https://github.com/Manuel-heav/p12-online-exam-auto-grading/issues/3) | Timed attempt and autosave |
| Alan Sultan | [@alan-sultan](https://github.com/alan-sultan) | Grading and Notifications | [#4](https://github.com/Manuel-heav/p12-online-exam-auto-grading/issues/4) | Score and result message |
| Amanuael Kebede | [@Manuel-heav](https://github.com/Manuel-heav) | Reports and Analysis | [#5](https://github.com/Manuel-heav/p12-online-exam-auto-grading/issues/5) | Filtered analytics and PDF |

Each package contains service or substantial UI behavior, contract work, tests, and a presentation segment. Grading and Notifications are paired because each is smaller; Reports includes the Python analysis tool. Everyone reviews Compose, the diagram, report and slides.

## Common setup and PR workflow

1. Accept the GitHub repository invitation. Clone the repo while signed into **your own** account. In the clone run `git config user.name "Your Name"` and `git config user.email "your-verified-email"`. Check `git config user.name` before committing.
2. Install dependencies with `python3 -m pip install -r requirements.txt`. Run the baseline: `PYTHONPATH=. python3 -m pytest -q` and `docker compose config -q`.
3. Start from updated main: `git switch main && git pull && git switch -c <your-branch>`. Change only your owned component, with coordinated edits to shared files. After route/model changes run `PYTHONPATH=. python3 contracts/generate.py`.
4. Test your changes and the full suite. With Docker Desktop, use `docker compose up --build -d`, test an instructor and student at `http://localhost:8080`, then `docker compose down`. Use synthetic records.
5. Make at least two meaningful commits, one for behavior and one for tests, contract or UI. Stage only your files with `git add <files>`; commit with a descriptive `feat(...)`, `fix(...)` or `test(...)` message. Push with `git push -u origin <your-branch>`.
6. Open a PR to main, link your issue, summarize the behavior and include test evidence. Request one peer review; resolve comments and merge after CI passes. Suggested review circle: Bemnet → Amanuel Melkamu → Alazar → Alan → Amanuael → Bemnet. Record PR/commit links for the slides and final report.

## Bemnet: Authentication and roles

**Branch:** `bemnet/auth-roles`. **Files:** `services/auth.py`, shared authentication checks in `shared/core.py`, login/registration view in `web/app.js`, `contracts/auth.openapi.json`, auth tests. **Endpoints:** `POST /api/auth/register`, `POST /api/auth/login`, `GET /api/auth/verify`.

- Improve duplicate-email, weak-password and malformed-input validation; keep public registration student-only. Show clear UI errors and loading state.
- Test invalid credentials, duplicate accounts, a tampered/expired token, and a student attempting an instructor-only action. Regenerate the contract if schemas change.
- Demo both roles and one denied action. Suggested commits: `feat(auth): improve registration and login validation`; `test(auth): cover tokens and role boundaries`.

## Amanuel Melkamu: Question Bank

**Branch:** `amanuel/question-bank`. **Files:** `services/bank.py`, question view in `web/app.js`, `contracts/bank.openapi.json`, bank tests. **Endpoints:** `GET/POST /api/bank/questions`.

- Add instructor-owned question editing and safe archive/deletion for questions already used in exams; add a topic filter. Keep historical exam records intact.
- Add edit and filter controls to the question library. Validate four nonempty options and correct index. Keep `correct_index` out of the student attempt response.
- Test ownership, filtering, invalid options and used-question handling. Demo creating, editing and filtering a question. Suggested commits: `feat(bank): manage and filter questions`; `test(bank): cover ownership and validation`.

## Alazar Zemene: Exam Scheduler and Attempts

**Branch:** `alazar/exam-attempts`. **Files:** `services/exam.py`, exam/attempt views in `web/app.js`, `contracts/exam.openapi.json`, exam tests. **Endpoints:** `/api/exam/exams`, `/api/exam/attempts/{id}/answers`, `/api/exam/attempts/{id}/submit`.

- Make deadline enforcement consistent on fetch, autosave and submit. Prevent restart from extending time and make submit retry idempotent so it cannot create another result.
- Show save success/failure and the server deadline in the attempt UI. Ensure refresh resumes the same attempt and pending answers save before submit.
- Test early start, closed exam, deadline, resume, duplicate submit and cross-student access. Demo start → save → refresh → resume → submit. Suggested commits: `fix(exam): enforce deadlines and one attempt`; `test(exam): cover autosave and retries`.

## Alan Sultan: Grading and Notifications

**Branch:** `alan/grading-notifications`. **Files:** `services/grading.py`, `services/notifications.py`, notification view in `web/app.js`, both contracts, component tests. **Endpoints:** `POST /internal/grade`, `GET /api/notifications/notifications`, `POST /api/notifications/notifications/{id}/read`.

- Verify blank answers, invalid option indices, question order, zero questions and pass-mark boundaries. Keep answer keys internal and scoring deterministic.
- Expose the existing mark-read endpoint in the UI with unread counts. Handle delivery failure so submit retries cannot duplicate grades/results; coordinate any exam-service edit with Alazar.
- Test scoring boundaries, notification ownership and a failed downstream delivery. Demo score and notification. Suggested commits: `fix(grading): handle edge cases and retries`; `feat(notifications): add unread controls and tests`.

## Amanuael Kebede: Reports and Analysis

**Branch:** `amanuael/reports-analytics`. **Files:** `services/reports.py`, `web/reports.js`, `web/reports.css`, `analysis/`, report contract and tests. **Endpoints:** `GET /api/reports/results`, `/summary`, `/export.pdf`.

- The branch has genuine commits for filtered report endpoints, the analytics dashboard, and a synthetic score-distribution output aligned with the live report. Review exam/date filters, invalid date order, score bands, topic and question analysis, role scoping and filtered PDF. Check instructor/student and narrow-screen views.
- Run `node --check web/reports.js`, the test suite and `python3 analysis/analyze.py`. Inspect `artifacts/` and the [executed, shared Colab copy](https://colab.research.google.com/drive/1U27leDA53GC-xKcIcUxf5Wc0vemUztga). The cloud run and README link are complete; explain the synthetic figures during the demo.
- Demo filters, chart, question analysis, PDF and synthetic data. Existing commits: `feat(reports): filter results and explain score distribution`; `feat(web): add filtered analytics dashboard and PDF export`; `feat(analysis): align synthetic score bands with live reports`.

## Submission checklist

- Five individually authored PRs merged after peer review; CI green on final main; record commit, PR and run URLs.
- Docker demonstration works for instructor and student with synthetic records. Rehearse each segment and understand source changes.
- Update the report and slides with final PR links and measured test evidence. The Colab URL is already linked. Verify the assignment PDF upload format and submit by **18 December 2026**.
