# P12 - Online Exam and Auto-Grading System

A component-based, runnable classroom demo for SWEG5107. Instructors manage an objective question bank and timed exams. Students register, take exams with server autosave, and receive automatic grades. Instructors see filtered results and question difficulty, and export a PDF.

Private team repository: [Manuel-heav/p12-online-exam-auto-grading](https://github.com/Manuel-heav/p12-online-exam-auto-grading). The five named ownership issues and branch instructions are in [the team contribution guide](docs/contributions.md). The [member implementation guide](docs/member-code-guide.md) contains each person's file locations, copyable proposed code, tests and commits. Invitations were sent to the four teammates; GitHub issue assignment becomes available after they accept.

## Run the demo

1. Install Docker Desktop and start its engine.
2. Copy `.env.example` to `.env`; set two different random secrets and change the instructor password. Compose refuses to start without the secrets.
3. Run `docker compose up --build -d`.
4. Open `http://localhost:8080`.
5. Sign in with the instructor credentials from `.env`. Create two or more questions and an exam whose start time is now and whose end time is later. Sign out, register a student, start the exam, answer it, and submit. Sign back in as instructor to inspect results.
6. Stop with `docker compose down`. Use `docker compose down -v` only when you intentionally want to erase demo data.

For a prepared presentation dataset, run `python3 scripts/seed_demo.py` after step 3. It creates one open four-question exam and two synthetic results (one pass, one fail). It is safe to rerun because it checks whether that demo exam already exists.

## Hosted visual preview

[Examora on Vercel](https://p12-examora.vercel.app) is a public, interactive **synthetic visual preview** of this project. Its chart filters use sample data; it does not accept live exams or student information. The functional instructor and student application uses the Docker services and persistent SQLite volumes described above. The static preview source is in [`showcase/`](showcase/).

The example instructor account is for local demonstrations only. Do not deploy this version to a public server without HTTPS, stronger account provisioning, secret management, and an audit log. Only synthetic or anonymised data should be entered.

## Components and contracts

| Component | Responsibility | Provided interface | Required interface | Container |
|---|---|---|---|---|
| Authentication | Student registration, sign-in, role verification | `/register`, `/login`, `/verify` | SQLite | `auth` |
| Question Bank | Instructor question CRUD subset, answer keys | `/questions`, `/internal/questions` | Authentication | `bank` |
| Exam Scheduler & Attempts | Exam schedule, server timer, autosave, submit | `/exams`, `/attempts` | Authentication, Bank, Grading, Reports, Notifications | `exam` |
| Auto-Grading | Objective scoring | `/internal/grade` | Bank | `grading` |
| Notifications | In-app result messages | `/internal/notify`, `/notifications` | Authentication | `notifications` |
| Reports | Filtered results, question analysis, PDF export | `/results`, `/summary`, `/export.pdf` | Authentication | `reports` |

The six versioned OpenAPI JSON contracts are in [`contracts/`](contracts/). FastAPI also serves `/openapi.json` for each container internally. [`docs/component-diagram.puml`](docs/component-diagram.puml) has the UML ball and socket component model. [`docs/workflows.md`](docs/workflows.md) shows four user, component, data and deployment workflows. Each stateful service owns a separate SQLite database volume. Nginx is a seventh container and proxies the public endpoints.

Composition is hierarchical at the web entry point and sequential for the submit flow; the result path is mediated by the exam service. Services communicate over HTTP with an internal service key. The question bank alone holds answer keys, and the student attempt view omits them.

## Tests and analysis

```bash
python3 -m pip install -r requirements.txt
PYTHONPATH=. python3 -m pytest -q
python3 analysis/analyze.py
PYTHONPATH=. python3 contracts/generate.py
```

The tests cover password/token behavior, scoring, role control, a six-component integration path, report storage, notification delivery, and PDF bytes. GitHub Actions runs tests and a Docker build on each push and pull request.

[`analysis/online_exam_analysis.ipynb`](analysis/online_exam_analysis.ipynb) is a self-contained Google Colab notebook; it uses pandas and NumPy on synthetic records. [Open the executed, viewer-accessible Colab copy](https://colab.research.google.com/drive/1U27leDA53GC-xKcIcUxf5Wc0vemUztga). Generated CSV and Excel outputs are in [`artifacts/`](artifacts/). These demonstration figures are **not** the live app's results.

## Tool plan

| Course tool | Why chosen | Evidence |
|---|---|---|
| GitHub | Branches, pull requests, review, visible individual commits, CI | This repository, `.github/workflows/ci.yml`, contribution plan |
| Python data analysis in Colab | Clean and aggregate synthetic exam results without personal data | Notebook, source script, CSV and Excel outputs |

The Colab copy was run on 14 December 2026 with synthetic data only and is shared for anyone with the link to view. The repository notebook and generated files remain reproducible without a Google account.

## Deliverables

- [`docs/project-report.pdf`](docs/project-report.pdf): 8-12 page report with scope, tool plan, interfaces, reuse, integration, packaging and testing.
- [`docs/p12-presentation.pptx`](docs/p12-presentation.pptx): 10-slide presentation with speaker notes and live demo sequence.
- [`docs/contributions.md`](docs/contributions.md): five-member ownership and honest Git history plan.
- [`docs/member-code-guide.md`](docs/member-code-guide.md): code and tests for each member to implement in their own branch.
- [`docs/demo-checklist.md`](docs/demo-checklist.md): live presentation sequence.

## Reused components and sources

The project reuses FastAPI for HTTP routing, validation and OpenAPI generation ([official docs](https://fastapi.tiangolo.com/features/)); SQLite from Python's standard library for small, isolated stores ([official docs](https://docs.python.org/3/library/sqlite3.html)); Docker Compose for multi-container packaging ([official docs](https://docs.docker.com/compose/)); Nginx for static serving and routing ([official docs](https://nginx.org/en/docs/)); ReportLab for PDF exports ([official docs](https://docs.reportlab.com/)); pandas and NumPy for synthetic analysis ([pandas](https://pandas.pydata.org/docs/), [NumPy](https://numpy.org/doc/)); and GitHub Actions for CI ([official docs](https://docs.github.com/en/actions)). AI assistance (OpenAI Codex) was used to draft the initial implementation, tests, documentation and design. Every student must understand, revise, and be able to explain the component they claim as their contribution.
