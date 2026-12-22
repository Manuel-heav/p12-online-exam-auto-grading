# P12 team contributions

All five pull requests merged into [main](https://github.com/Manuel-heav/p12-online-exam-auto-grading/tree/main) on 22 December 2026. The links below preserve each author's work and the review discussion. The repository is private, so reviewers need access to follow GitHub links. The ZIP contains the project files and this record. Full commit history lives on GitHub.

| Member | Component | Issue | Pull request | Selected commits |
|---|---|---|---|---|
| Bemnet | Authentication and roles | [#1](https://github.com/Manuel-heav/p12-online-exam-auto-grading/issues/1) | [#7](https://github.com/Manuel-heav/p12-online-exam-auto-grading/pull/7) | [`8b21524`](https://github.com/Manuel-heav/p12-online-exam-auto-grading/commit/8b21524), [`2df10af`](https://github.com/Manuel-heav/p12-online-exam-auto-grading/commit/2df10af) |
| Amanuel Melkamu | Question bank | [#2](https://github.com/Manuel-heav/p12-online-exam-auto-grading/issues/2) | [#9](https://github.com/Manuel-heav/p12-online-exam-auto-grading/pull/9) | [`8c5e1b9`](https://github.com/Manuel-heav/p12-online-exam-auto-grading/commit/8c5e1b9), [`2fefcfe`](https://github.com/Manuel-heav/p12-online-exam-auto-grading/commit/2fefcfe) |
| Alazar Zemene | Exams and attempts | [#3](https://github.com/Manuel-heav/p12-online-exam-auto-grading/issues/3) | [#8](https://github.com/Manuel-heav/p12-online-exam-auto-grading/pull/8) | [`96433e8`](https://github.com/Manuel-heav/p12-online-exam-auto-grading/commit/96433e8), [`ad52232`](https://github.com/Manuel-heav/p12-online-exam-auto-grading/commit/ad52232) |
| Alan Sultan | Grading and notifications | [#4](https://github.com/Manuel-heav/p12-online-exam-auto-grading/issues/4) | [#10](https://github.com/Manuel-heav/p12-online-exam-auto-grading/pull/10) | [`0736162`](https://github.com/Manuel-heav/p12-online-exam-auto-grading/commit/0736162), [`d07d042`](https://github.com/Manuel-heav/p12-online-exam-auto-grading/commit/d07d042) |
| Amanuael Kebede | Reports and analysis | [#5](https://github.com/Manuel-heav/p12-online-exam-auto-grading/issues/5) | [#6](https://github.com/Manuel-heav/p12-online-exam-auto-grading/pull/6) | [`419c884`](https://github.com/Manuel-heav/p12-online-exam-auto-grading/commit/419c884), [`feec76a`](https://github.com/Manuel-heav/p12-online-exam-auto-grading/commit/feec76a), [`d218f33`](https://github.com/Manuel-heav/p12-online-exam-auto-grading/commit/d218f33), [`0a7bbe6`](https://github.com/Manuel-heav/p12-online-exam-auto-grading/commit/0a7bbe6) |

## Integration checks

[GitHub Actions run 50998826623](https://github.com/Manuel-heav/p12-online-exam-auto-grading/actions/runs/50998826623) passed on the [combined code at 55b5242](https://github.com/Manuel-heav/p12-online-exam-auto-grading/commit/55b52428f6e25613f98a53b4f7302ff553764a08). The run covers Python and JavaScript, Compose configuration and the Exam Docker build. The [README](../README.md#tests-and-analysis) gives the local commands.

Amanuael Kebede resolved conflicts in the shared browser interface and test file. The follow-up changes [lock published questions](https://github.com/Manuel-heav/p12-online-exam-auto-grading/commit/80582d2), [restrict reference checks to internal services](https://github.com/Manuel-heav/p12-online-exam-auto-grading/commit/b94e144) and [keep the latest report filters and download in sync](https://github.com/Manuel-heav/p12-online-exam-auto-grading/commit/0a7bbe6). These changes are separate from the original member commits. OpenAI Codex assisted with coding, testing, integration and documentation.

The local suite passed 26 Python tests and one JavaScript regression test. A seven-container Docker run and a Chrome walkthrough verified question creation and editing, publication, student registration, autosave, refresh, resume, grading, notifications and filtered PDF export. A single correct answer produced 1/1. The [separate four-question demo](demo-checklist.md) uses two synthetic learners.

## Who presents each part

1. **Bemnet** — Show student registration and explain why a student cannot create questions.
2. **Amanuel Melkamu** — Edit a draft, filter by topic and publish an exam. Explain how archiving preserves earlier attempts.
3. **Alazar Zemene** — Save an answer, refresh, resume and explain how the server enforces expiry.
4. **Alan Sultan** — Submit an attempt, explain answer validation and mark the result notice as read.
5. **Amanuael Kebede** — Filter by exam and UTC dates, export the PDF and compare live results with the synthetic notebook.

The [original implementation guide](member-code-guide.md) preserves the proposed code for reference. The merged source and tests contain the final implementation.
