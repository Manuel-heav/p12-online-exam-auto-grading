# 15-minute presentation and live demo

1. **0:00-1:00** — Problem, scope and four key features (Beimnet Tadesse).
2. **1:00-3:00** — Component diagram, provided and required interfaces (Beimnet Tadesse and Amanuel Melkamu).
3. **3:00-5:00** — Sign in as instructor, create a question and schedule an exam (Amanuel Melkamu).
4. **5:00-8:00** — Register a synthetic student, start the exam, select answers, refresh or resume, show the server timer and autosave (Alazar Zemene).
5. **8:00-10:00** — Submit and explain the server-side grading and in-app notification (Alan Sultan).
6. **10:00-12:00** — Sign in as instructor, inspect pass rate/question analysis and export a PDF (Amanuael Kebede).
7. **12:00-14:00** — Show OpenAPI contract, Docker Compose, test result, GitHub Actions and Python notebook (all members).
8. **14:00-15:00** — Reuse, tradeoffs and questions (all members).

## Before presenting

Start Docker Compose using the [setup instructions](../README.md#run-the-demo). Use separate browser profiles for the instructor and the synthetic student. Check that the exam window is open. Wait for the save confirmation before refreshing.

Run `python3 scripts/seed_demo.py` with the project dependencies installed to prepare **SCD Component Design Demo**. Filter the instructor report to that exam. Two synthetic students scored 4/4 and 1/4, so the average is 62.5% and the pass rate is 50%. The script skips an existing demo of the same name. If its seven-day window has passed, create a fresh exam for the live attempt.

## Backup evidence

- Open the [instructor screenshot](demo/instructor-report.png) and the [matching exported PDF](demo/synthetic-results.pdf) if the services are unavailable.
- Show the [six pull requests and the passing CI run](contributions.md). The repository requires GitHub access.
- Use the [executed Colab notebook](https://colab.research.google.com/drive/1U27leDA53GC-xKcIcUxf5Wc0vemUztga) or the [offline workbook](../artifacts/analysis_dashboard.xlsx) to explain the separate 100-attempt analysis.
