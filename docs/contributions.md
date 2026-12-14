# Five-member contribution plan

The supplied assignment checks the Git history **and** the presentation. The present code is an AI-assisted draft; do not fabricate authorship or have one person commit as the others. Each member should inspect, test, revise and own a component, then make real commits from their own GitHub account and explain that work during the demo.

| Member | Component ownership | Concrete work to review and commit | Presentation responsibility |
|---|---|---|---|
| 1 | Authentication | `services/auth.py`, sign-in/registration UI, token and role tests; improve account validation and error messages | Roles and login |
| 2 | Question Bank | `services/bank.py`, question entry UI, bank contract; add question edit/delete or topic filter and its test | Question bank and interface |
| 3 | Exam Scheduler & Attempts | `services/exam.py`, exam creation and taking UI; improve resume/autosave and timer edge tests | Timed exam live demo |
| 4 | Auto-Grading + Notifications | `services/grading.py`, `services/notifications.py`; test downstream retry behavior and add notification read/unread controls | Grading and event flow |
| 5 | Reports + Analysis | `services/reports.py`, `analysis/`, PDF report; add report filters and verify analysis output | Results, question analysis, data tool |

Each member owns at least one service, one test or contract change, and one presentation segment. Infrastructure and docs should be reviewed by all five. Scope is approximately balanced by combining the smaller grading and notification components, and the report and analysis work.

## Suggested branch and pull request sequence

1. Create private GitHub repository, invite all five members, protect `main` if the account tier permits, and require one teammate's review.
2. Make one transparent bootstrap commit for the current AI-assisted draft. This is a starting point, **not** a student's claimed contribution.
3. Each member creates a feature branch (`member-1-auth`, etc.), makes 2-3 meaningful commits for their own reviewed changes, and opens a pull request. Suggested commit messages:
   - M1: `feat(auth): validate accounts and role boundaries`; `test(auth): cover invalid tokens and registration`
   - M2: `feat(bank): support question editing and topic filtering`; `test(bank): cover ownership and option validation`
   - M3: `feat(exam): make expired attempts resumable`; `test(exam): cover autosave and deadlines`
   - M4: `feat(notifications): add read and unread controls`; `test(grading): cover missing answers and event retries`
   - M5: `feat(reports): add exam filters and question analysis`; `docs(analysis): execute notebook and explain findings`
4. Have another member review each pull request before merge. Capture the GitHub Actions result and pull request history for the submission.

Do not simply split existing untouched files into five commits: the rubric explicitly asks for individual contribution. The team should make the refinements above and cite the AI-assisted starting point in the report.
