# P12 team contributions

Five members contributed six pull requests to [main](https://github.com/Manuel-heav/p12-online-exam-auto-grading/tree/main). The links below open the private repository.

| Member | Component | Issue | Pull request | Selected commits |
|---|---|---|---|---|
| Beimnet Tadesse | Registration, roles and sign-in protection | [#1](https://github.com/Manuel-heav/p12-online-exam-auto-grading/issues/1) | [#7](https://github.com/Manuel-heav/p12-online-exam-auto-grading/pull/7), [#11](https://github.com/Manuel-heav/p12-online-exam-auto-grading/pull/11) | [`8b21524`](https://github.com/Manuel-heav/p12-online-exam-auto-grading/commit/8b21524), [`2df10af`](https://github.com/Manuel-heav/p12-online-exam-auto-grading/commit/2df10af), [`ac1a13c`](https://github.com/Manuel-heav/p12-online-exam-auto-grading/commit/ac1a13c), [`1c745e3`](https://github.com/Manuel-heav/p12-online-exam-auto-grading/commit/1c745e3) |
| Amanuel Melkamu | Question bank | [#2](https://github.com/Manuel-heav/p12-online-exam-auto-grading/issues/2) | [#9](https://github.com/Manuel-heav/p12-online-exam-auto-grading/pull/9) | [`8c5e1b9`](https://github.com/Manuel-heav/p12-online-exam-auto-grading/commit/8c5e1b9), [`2fefcfe`](https://github.com/Manuel-heav/p12-online-exam-auto-grading/commit/2fefcfe) |
| Alazar Zemene | Exams and attempts | [#3](https://github.com/Manuel-heav/p12-online-exam-auto-grading/issues/3) | [#8](https://github.com/Manuel-heav/p12-online-exam-auto-grading/pull/8) | [`96433e8`](https://github.com/Manuel-heav/p12-online-exam-auto-grading/commit/96433e8), [`ad52232`](https://github.com/Manuel-heav/p12-online-exam-auto-grading/commit/ad52232) |
| Alan Sultan | Grading and notifications | [#4](https://github.com/Manuel-heav/p12-online-exam-auto-grading/issues/4) | [#10](https://github.com/Manuel-heav/p12-online-exam-auto-grading/pull/10) | [`0736162`](https://github.com/Manuel-heav/p12-online-exam-auto-grading/commit/0736162), [`d07d042`](https://github.com/Manuel-heav/p12-online-exam-auto-grading/commit/d07d042) |
| Amanuael Kebede | Reports and analysis | [#5](https://github.com/Manuel-heav/p12-online-exam-auto-grading/issues/5) | [#6](https://github.com/Manuel-heav/p12-online-exam-auto-grading/pull/6) | [`419c884`](https://github.com/Manuel-heav/p12-online-exam-auto-grading/commit/419c884), [`feec76a`](https://github.com/Manuel-heav/p12-online-exam-auto-grading/commit/feec76a), [`d218f33`](https://github.com/Manuel-heav/p12-online-exam-auto-grading/commit/d218f33), [`0a7bbe6`](https://github.com/Manuel-heav/p12-online-exam-auto-grading/commit/0a7bbe6) |

## Integration checks

[GitHub Actions run 51041870540](https://github.com/Manuel-heav/p12-online-exam-auto-grading/actions/runs/51041870540) passed on [commit 80013e1](https://github.com/Manuel-heav/p12-online-exam-auto-grading/commit/80013e155f0c9e41e7a10898a94753be054c5185). All 35 Python tests and four JavaScript tests passed. The workflow also validated the Compose configuration and built the Exam image.

The [authentication update](https://github.com/Manuel-heav/p12-online-exam-auto-grading/pull/11) limits failed sign-ins and preserves sessions during service interruptions. Integration fixes [protect published questions](https://github.com/Manuel-heav/p12-online-exam-auto-grading/commit/80582d2), [restrict reference checks to internal services](https://github.com/Manuel-heav/p12-online-exam-auto-grading/commit/b94e144) and [keep report filters and PDF downloads in sync](https://github.com/Manuel-heav/p12-online-exam-auto-grading/commit/0a7bbe6).

The seven-container demo verified a full exam from registration to grading, notification and PDF export. The [demo checklist](demo-checklist.md) includes each presenter’s part and the two-student example.
