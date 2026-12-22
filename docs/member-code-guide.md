# P12 member implementation guide

**Project:** Online Exam and Auto-Grading
**Deadline:** 18 December 2026
**Repository:** [Manuel-heav/p12-online-exam-auto-grading](https://github.com/Manuel-heav/p12-online-exam-auto-grading)

This is the handoff for the five named members. The code blocks for Bemnet, Amanuel Melkamu, Alazar and Alan are **proposed code in this document only**. They are not in the application yet. Each person should inspect the existing service, type the relevant code into their own branch, run the checks, make any needed corrections, and commit from their own GitHub identity. Do not claim the document commit as an implementation commit. Amanuael's report and analysis code is already implemented on his branch.

The starting application already supports registration, question creation, timed attempts, scoring, notifications and reports. The work below extends those functions. Unless a section says “replace”, keep the rest of the file intact. `web/app.js` has one function per line; use the function name to locate it.

## Shared start and finish

```bash
git switch main
git pull origin main
git switch -c YOUR-BRANCH
git config user.name "YOUR REAL NAME"
git config user.email "YOUR VERIFIED GITHUB EMAIL"
python3 -m pip install -r requirements.txt
PYTHONPATH=. python3 -m pytest -q
```

After editing a FastAPI route or model, run `PYTHONPATH=. python3 contracts/generate.py` and stage only your own contract JSON. Run `PYTHONPATH=. python3 -m pytest -q` and `node --check web/app.js` before pushing. If Docker is available, run `docker compose config -q` and `docker compose up --build -d`, perform your demo, then `docker compose down`. Push your branch and open a PR to `main` that links your issue. Use your own account and write commits that describe work you actually made. Each member should review one peer PR before the final merge.

## 1. Bemnet — Authentication and roles

**GitHub:** [BeimnetTadesse](https://github.com/BeimnetTadesse) · **Issue:** [#1](https://github.com/Manuel-heav/p12-online-exam-auto-grading/issues/1) · **Branch:** `bemnet/auth-roles`
**Own:** `services/auth.py`, the registration view in `web/app.js`, `tests/test_components.py`, `contracts/auth.openapi.json`.

### Backend code

In `services/auth.py`, add `import re` beside the other imports. Add this function immediately above `@app.post("/register", status_code=201)`:

```python
def validate_registration(data: Register):
    name = " ".join(data.name.split())
    email = data.email.strip().lower()
    if len(name) < 2:
        raise HTTPException(422, "Enter a full name")
    if not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", email):
        raise HTTPException(422, "Enter a valid email address")
    if len(data.password) > 128:
        raise HTTPException(422, "Password must be at most 128 characters")
    return name, email
```

In the existing `register` function, replace `email = data.email.strip().lower()` with `name, email = validate_registration(data)`. In its SQL argument tuple, replace `data.name.strip()` with `name`. Leave the student role fixed as `"student"`. This keeps the existing demo password valid while rejecting malformed accounts and excessive passwords.

### Browser code

In the existing `renderAuth` function in `web/app.js`, find its `onsubmit` handler. Directly after `e.preventDefault();` add:

```javascript
const submitButton = e.target.querySelector('button[type="submit"], button.primary');
submitButton.disabled = true;
```

At the end of the handler's existing `try ... catch`, change the catch ending from `catch(error){toast(error.message)}` to:

```javascript
catch(error) { toast(error.message); }
finally { submitButton.disabled = false; }
```

This stops duplicate clicks while registration or login is in flight. Keep the current error toast and session handling.

### Test code

Append this function to `tests/test_components.py`:

```python
def test_registration_rejects_malformed_accounts(monkeypatch, tmp_path):
    monkeypatch.setenv("DATA_DIR", str(tmp_path))
    with TestClient(auth.app) as client:
        base = {"name": "Test Student", "email": "student@example.test", "password": "password123"}
        assert client.post("/register", json={**base, "email": "not-an-email"}).status_code == 422
        assert client.post("/register", json={**base, "name": "   "}).status_code == 422
        assert client.post("/register", json={**base, "password": "a" * 129}).status_code == 422
        created = client.post("/register", json={**base, "email": " STUDENT@EXAMPLE.TEST "})
        assert created.status_code == 201
        assert created.json()["email"] == "student@example.test"
        assert created.json()["role"] == "student"
```

**Check:** `PYTHONPATH=. python3 -m pytest -q tests/test_components.py -k 'passwords or registration'`, then the full suite and the generated Auth contract. Demo invalid email, duplicate account, successful student sign-in and a student denied from `/api/bank/questions` creation.

**Suggested commits:** `feat(auth): validate registration and prevent duplicate submissions`; `test(auth): cover malformed accounts and student role`.

## 2. Amanuel Melkamu — Question Bank

**GitHub:** [Amanmelk12](https://github.com/Amanmelk12) · **Issue:** [#2](https://github.com/Manuel-heav/p12-online-exam-auto-grading/issues/2) · **Branch:** `amanuel/question-bank`
**Own:** `services/bank.py`, the question view in `web/app.js`, `tests/test_components.py`, `contracts/bank.openapi.json`.

The current `Question` model allows 2–6 options. Keep that API compatible with existing exams, while the browser continues to offer four. Archiving hides a question from the instructor's selection list while retaining it for historical attempts.

### Backend code

In `services/bank.py`, after the existing `CREATE TABLE` call inside `startup()`, add:

```python
        columns = {row[1] for row in db.execute("PRAGMA table_info(questions)")}
        if "archived" not in columns:
            db.execute("ALTER TABLE questions ADD COLUMN archived INTEGER NOT NULL DEFAULT 0")
```

Replace the existing `list_questions` function with:

```python
@app.get("/questions")
def list_questions(user=Depends(current_user), topic: str | None = None):
    instructor(user)
    with connect("bank") as db:
        if topic:
            rows = db.execute(
                "SELECT * FROM questions WHERE owner_id=? AND archived=0 "
                "AND lower(topic)=lower(?) ORDER BY id DESC",
                (user["id"], topic.strip()),
            ).fetchall()
        else:
            rows = db.execute(
                "SELECT * FROM questions WHERE owner_id=? AND archived=0 ORDER BY id DESC",
                (user["id"],),
            ).fetchall()
    return [serialize(row) for row in rows]
```

Add these routes immediately before `@app.post("/internal/questions")`:

```python
@app.put("/questions/{question_id}")
def update_question(question_id: int, data: Question, user=Depends(current_user)):
    instructor(user)
    if data.correct_index >= len(data.options) or any(not option.strip() for option in data.options):
        raise HTTPException(422, "A valid correct option and nonempty options are required")
    with connect("bank") as db:
        changed = db.execute(
            "UPDATE questions SET prompt=?,options=?,correct_index=?,topic=? "
            "WHERE id=? AND owner_id=? AND archived=0",
            (data.prompt.strip(), json.dumps([x.strip() for x in data.options]),
             data.correct_index, data.topic.strip(), question_id, user["id"]),
        ).rowcount
    if not changed:
        raise HTTPException(404, "Question not found")
    return {"id": question_id, **data.model_dump()}


@app.post("/questions/{question_id}/archive")
def archive_question(question_id: int, user=Depends(current_user)):
    instructor(user)
    with connect("bank") as db:
        changed = db.execute(
            "UPDATE questions SET archived=1 WHERE id=? AND owner_id=? AND archived=0",
            (question_id, user["id"]),
        ).rowcount
    if not changed:
        raise HTTPException(404, "Question not found")
    return {"archived": True}
```

The existing internal lookup intentionally still reads archived rows, so old exams can render. **Before merging**, coordinate with Alazar: changing an already published question changes its answer key. The safe policy is to prevent edits after publication, or to snapshot question content in the exam. For this deadline, implement a published-question guard if time permits; otherwise demonstrate editing only before an exam uses the question and state the limitation in your PR.

### Browser code

After the `state` declaration at the top of `web/app.js`, add `let questionTopicFilter = '';`. At the start of `questions()`, replace `let rows=await api('bank','/questions');` with:

```javascript
const allRows = await api('bank', '/questions');
const topics = [...new Set(allRows.map(q => q.topic))].sort();
const rows = questionTopicFilter
  ? await api('bank', `/questions?topic=${encodeURIComponent(questionTopicFilter)}`)
  : allRows;
const topicFilter = `<label>Topic <select id="topic-filter">
  <option value="">All topics</option>
  ${topics.map(topic => `<option value="${esc(topic)}"
    ${topic === questionTopicFilter ? 'selected' : ''}>${esc(topic)}</option>`).join('')}
</select></label>`;
```

Pass `topicFilter` as the fourth argument to the existing `heading('QUESTION BANK', ...)` call. Immediately after the `app.innerHTML = ...` assignment, add `document.getElementById('topic-filter').onchange = e => { questionTopicFilter = e.target.value; questions(); };`.

In `questions()` in `web/app.js`, replace the existing question-list item markup inside `rows.map(q=>...)` with markup containing buttons that carry `data-edit` and `data-archive` equal to `q.id`:

```javascript
`<div class="exam-item"><div class="exam-main"><strong>${esc(q.prompt)}</strong>
<small>${esc(q.topic)} · ${q.options.length} choices · Answer: ${esc(q.options[q.correct_index])}</small></div>
<button class="secondary" data-edit="${q.id}">Edit</button>
<button class="secondary" data-archive="${q.id}">Archive</button></div>`
```

After the existing `question-form.onsubmit` assignment, still inside `questions()`, add:

```javascript
document.querySelectorAll('[data-archive]').forEach(button => button.onclick = async () => {
  if (!confirm('Archive this question? Existing exam history will remain available.')) return;
  try {
    await api('bank', `/questions/${button.dataset.archive}/archive`, {method:'POST'});
    toast('Question archived'); questions();
  } catch (error) { toast(error.message); }
});
document.querySelectorAll('[data-edit]').forEach(button => button.onclick = () => {
  const q = rows.find(row => row.id === Number(button.dataset.edit));
  const form = document.getElementById('question-form');
  form.elements.topic.value = q.topic;
  form.elements.prompt.value = q.prompt;
  q.options.forEach((option, index) => {
    const input = form.elements[`option${index}`];
    if (input) input.value = option;
  });
  form.elements.correct.value = String(q.correct_index);
  form.dataset.editId = q.id;
  form.querySelector('button.primary').textContent = 'Update question →';
});
```

Replace the existing `question-form.onsubmit` assignment with this code before the new button handlers:

```javascript
document.getElementById('question-form').onsubmit = async e => {
  e.preventDefault();
  const f = new FormData(e.target);
  const payload = {
    topic: f.get('topic'), prompt: f.get('prompt'),
    options: [0, 1, 2, 3].map(i => f.get('option' + i)),
    correct_index: Number(f.get('correct'))
  };
  const id = e.target.dataset.editId;
  try {
    await api('bank', id ? `/questions/${id}` : '/questions',
      {method: id ? 'PUT' : 'POST', body: JSON.stringify(payload)});
    toast(id ? 'Question updated' : 'Question saved');
    questions();
  } catch (error) { toast(error.message); }
};
```

### Test code

Append to `tests/test_components.py`:

```python
def test_question_edit_filter_and_archive(monkeypatch, tmp_path):
    monkeypatch.setenv("DATA_DIR", str(tmp_path))
    bank.startup()
    owner = {"id": 7, "role": "instructor"}
    other = {"id": 8, "role": "instructor"}
    data = bank.Question(prompt="What is a component?", options=["A", "B"], correct_index=1, topic="Design")
    created = bank.create_question(data, owner)
    changed = data.model_copy(update={"prompt": "Which component is reusable?"})
    assert bank.update_question(created["id"], changed, owner)["prompt"] == changed.prompt
    assert len(bank.list_questions(owner, "design")) == 1
    assert bank.list_questions(owner, "other") == []
    with pytest.raises(HTTPException) as denied:
        bank.update_question(created["id"], changed, other)
    assert denied.value.status_code == 404
    assert bank.archive_question(created["id"], owner) == {"archived": True}
    assert bank.list_questions(owner) == []
    assert bank.internal_questions([created["id"]], None)[0]["prompt"] == changed.prompt
```

**Check:** `PYTHONPATH=. python3 -m pytest -q tests/test_components.py -k 'question'`, then full suite, JS syntax and Bank contract. Demo create → edit → filter → archive; show an archived question still appears in a historical attempt.

**Suggested commits:** `feat(bank): edit filter and archive owned questions`; `test(bank): cover filtering ownership and history`.

## 3. Alazar Zemene — Exam Scheduler and Attempts

**GitHub:** [alazem](https://github.com/alazem) · **Issue:** [#3](https://github.com/Manuel-heav/p12-online-exam-auto-grading/issues/3) · **Branch:** `alazar/exam-attempts`
**Own:** `services/exam.py`, attempt view in `web/app.js`, `tests/test_components.py`, `contracts/exam.openapi.json`.

The service already limits a student's first start, caps the deadline at the exam close, rejects late saves and avoids a duplicate graded result on retry. Your work makes the server deadline explicit in the response and stops the browser from claiming success after a failed save.

### Backend code

In `services/exam.py`, replace `attempt_view` with:

```python
def attempt_view(attempt, exam):
    questions = service_call("bank", "/internal/questions", "POST", exam["question_ids"])
    safe = [{key: q[key] for key in ("id", "prompt", "options", "topic")} for q in questions]
    expired = utc_now() >= datetime.fromisoformat(attempt["deadline_at"])
    return {"attempt_id": attempt["id"], "exam": public_exam(exam),
            "deadline_at": attempt["deadline_at"], "expired": expired,
            "answers": json.loads(attempt["answers"]),
            "submitted": bool(attempt["submitted_at"]),
            "result": json.loads(attempt["result"]) if attempt["result"] else None,
            "questions": safe}
```

In `save_answers`, keep the existing checks and add this after `exam = get_exam(...)`:

```python
        if user["role"] != "student":
            raise HTTPException(403, "Student role required")
```

`get_attempt` already scopes by student ID. Do not change it to an unscoped lookup. Keep submit callable after expiry so a timed-out attempt can still be graded with its last saved answers.

### Browser code

Replace `saveAttempt` in `web/app.js` with:

```javascript
async function saveAttempt(silent=false) {
  if (!state.attempt || state.attempt.submitted) return false;
  const answers = {};
  document.querySelectorAll('input[name^="q-"]:checked').forEach(input => {
    answers[input.name.slice(2)] = Number(input.value);
  });
  try {
    const result = await api('exam', `/attempts/${state.attempt.attempt_id}/answers`,
      {method:'PUT', body:JSON.stringify({answers})});
    state.attempt.answers = answers;
    const status = document.getElementById('save-state');
    if (status) status.textContent = `Saved at ${new Date(result.saved_at).toLocaleTimeString()}`;
    if (!silent) toast('Answers saved');
    return true;
  } catch (error) {
    const status = document.getElementById('save-state');
    if (status) status.textContent = `Save failed: ${error.message}`;
    if (!silent) toast(error.message);
    return false;
  }
}
```

In the `submit-exam` click handler inside `attemptPage`, replace `await saveAttempt(true);try{` with:

```javascript
const saved = await saveAttempt(true);
if (!saved && Date.now() < Date.parse(a.deadline_at)) {
  toast('Save failed. Retry before submitting.');
  return;
}
try {
```

When the deadline has passed, a save is expected to fail; submitting the last saved answers is allowed. Keep the existing timer and result display.

### Test code

Append to `tests/test_components.py`:

```python
def test_attempt_expiry_and_resume(monkeypatch, tmp_path):
    monkeypatch.setenv("DATA_DIR", str(tmp_path))
    exam.startup()
    student = {"id": 3, "role": "student"}
    with exam.connect("exam") as db:
        now = datetime.now(timezone.utc)
        db.execute("INSERT INTO exams(instructor_id,title,question_ids,starts_at,ends_at,duration_minutes,pass_percent) "
                   "VALUES(?,?,?,?,?,?,?)",
                   (7, "Demo", "[10]", (now-timedelta(minutes=1)).isoformat(),
                    (now+timedelta(hours=1)).isoformat(), 15, 50))
        db.execute("INSERT INTO attempts(exam_id,student_id,started_at,deadline_at) VALUES(?,?,?,?)",
                   (1, 3, now.isoformat(), (now-timedelta(seconds=1)).isoformat()))
    monkeypatch.setattr(exam, "service_call", lambda *args: [
        {"id": 10, "prompt": "What is a component?", "options": ["A", "B"], "topic": "Design"}])
    view = exam.fetch_attempt(1, student)
    assert view["expired"] is True
    assert "correct_index" not in str(view)
    assert exam.start_exam(1, student)["attempt_id"] == 1
    with pytest.raises(HTTPException) as error:
        exam.save_answers(1, exam.SaveAnswers(answers={"10": 1}), student)
    assert error.value.status_code == 409
    with pytest.raises(HTTPException) as error:
        exam.fetch_attempt(1, {"id": 4, "role": "student"})
    assert error.value.status_code == 404
```

**Check:** `PYTHONPATH=. python3 -m pytest -q tests/test_components.py -k 'exam or attempt'`, then full suite, JS syntax and Exam contract. Demo refresh/resume, server deadline, failed save message, expiry and one graded result after submit retry.

**Suggested commits:** `fix(exam): expose expiry and report failed saves`; `test(exam): cover expired resume and access scope`.

## 4. Alan Sultan — Auto-Grading and Notifications

**GitHub:** [alan-sultan](https://github.com/alan-sultan) · **Issue:** [#4](https://github.com/Manuel-heav/p12-online-exam-auto-grading/issues/4) · **Branch:** `alan/grading-notifications`
**Own:** `services/grading.py`, notification view in `web/app.js`, `tests/test_components.py`, `contracts/grading.openapi.json`, `contracts/notifications.openapi.json`.

The grading service already calculates score and percentage, and Notifications already has a mark-read endpoint. Add strict answer validation at the grading boundary and make the existing read action usable in the browser.

### Backend code

In `services/grading.py`, replace `grade` with:

```python
def grade(questions, answers):
    valid = {str(q["id"]): len(q["options"]) for q in questions}
    for key, selected in answers.items():
        if (key not in valid or isinstance(selected, bool) or
                not isinstance(selected, int) or selected < 0 or selected >= valid[key]):
            raise HTTPException(422, "Answers contain an unknown question or option")
    details = []
    for question in questions:
        selected = answers.get(str(question["id"]))
        correct = selected == question["correct_index"]
        details.append({"question_id": question["id"], "topic": question["topic"],
                        "selected_index": selected, "correct_index": question["correct_index"],
                        "correct": correct})
    points = sum(item["correct"] for item in details)
    return {"score": points, "total": len(details),
            "percent": round(100 * points / len(details), 1) if details else 0,
            "details": details}
```

The existing `grade_submission` route already rejects empty or duplicate question ID lists. Keep its bank lookup. In `services/notifications.py`, the read endpoint already scopes the update by `user_id`; do not duplicate the endpoint. In the existing `test_grading_rules` fixture in `tests/test_components.py`, add `"options": ["A", "B"]` to each question dictionary because the stronger grading boundary checks option length.

### Browser code

Replace `notifications` in `web/app.js` with:

```javascript
async function notifications() {
  const rows = await api('notifications', '/notifications');
  const unread = rows.filter(item => !item.read).length;
  app.innerHTML = `${heading('UPDATES', 'Notifications',
    `${unread} unread update${unread === 1 ? '' : 's'}`)}
    <div class="card">${rows.map(n => `
      <div class="notice"><strong>${esc(n.title)}</strong>
      <small>${esc(n.message)} · ${date(n.created_at)}</small>
      ${n.read ? '<span class="pill">Read</span>' :
        `<button class="secondary" data-read="${n.id}">Mark read</button>`}
      </div>`).join('') || '<div class="empty">No notifications yet.</div>'}</div>`;
  document.querySelectorAll('[data-read]').forEach(button => button.onclick = async () => {
    button.disabled = true;
    try {
      await api('notifications', `/notifications/${button.dataset.read}/read`, {method:'POST'});
      notifications();
    } catch (error) {
      button.disabled = false;
      toast(error.message);
    }
  });
}
```

### Test code

Append to `tests/test_components.py`:

```python
def test_grading_rejects_invalid_answers():
    questions = [{"id": 1, "topic": "Design", "options": ["A", "B"], "correct_index": 1}]
    assert grading.grade(questions, {})["score"] == 0
    assert grading.grade(questions, {"1": 1})["percent"] == 100.0
    for answers in ({"2": 0}, {"1": -1}, {"1": 2}, {"1": True}):
        with pytest.raises(HTTPException) as error:
            grading.grade(questions, answers)
        assert error.value.status_code == 422


def test_notification_read_is_scoped(monkeypatch, tmp_path):
    monkeypatch.setenv("DATA_DIR", str(tmp_path))
    notifications.startup()
    notice_id = notifications.notify(
        notifications.Notice(event_key="result:91", user_id=3,
                             title="Graded", message="Ready"), None)["id"]
    assert notifications.read_notification(notice_id, {"id": 4}) == {"updated": False}
    assert notifications.list_notifications({"id": 3})[0]["read"] == 0
    assert notifications.read_notification(notice_id, {"id": 3}) == {"updated": True}
    assert notifications.list_notifications({"id": 3})[0]["read"] == 1
```

**Check:** `PYTHONPATH=. python3 -m pytest -q tests/test_components.py -k 'grading or notification'`, then full suite and JS syntax. Demo correct/blank score, rejected invalid answer, one result notice, and mark-read count. Discuss downstream retry behavior with Alazar before editing `services/exam.py`.

**Suggested commits:** `fix(grading): validate option selections`; `feat(notifications): add mark-read UI and ownership tests`.

## 5. Amanuael Kebede — Reports and Analysis

**GitHub:** [Manuel-heav](https://github.com/Manuel-heav) · **Issue:** [#5](https://github.com/Manuel-heav/p12-online-exam-auto-grading/issues/5) · **Branch:** `amanuael/reports-analytics` · **PR:** [#6](https://github.com/Manuel-heav/p12-online-exam-auto-grading/pull/6)
**Own:** `services/reports.py`, `web/reports.js`, `web/reports.css`, `analysis/analyze.py`, notebook, artifacts, tests and report contract.

This part is already in the application branch, so do **not** paste a second copy. The following is the actual score-band logic to present and explain. In `services/reports.py`, `summary` returns four bands after applying exam and date filters and role scoping:

```python
    bands = []
    for label, lower, upper in (("0-39%", 0, 40), ("40-59%", 40, 60),
                                ("60-79%", 60, 80), ("80-100%", 80, 101)):
        count = sum(lower <= row["percent"] < upper for row in rows)
        bands.append({"label": label, "count": count,
                      "share": round(100 * count / len(rows), 1) if rows else 0})
```

In `analysis/analyze.py`, the synthetic CSV and Excel distribution uses matching boundaries:

```python
    labels = ["0-39%", "40-59%", "60-79%", "80-100%"]
    results["score_band"] = pd.cut(results["percent"],
                                   bins=[-1, 39, 59, 79, 100], labels=labels)
```

The dashboard in `web/reports.js` fetches `/summary` and `/results` with the selected exam/date filters; `web/reports.css` styles the visual cards and narrow layout. The PDF endpoint uses the same filter arguments. Explain the distinction between synthetic notebook data and live app data during the presentation.

**Check:** `PYTHONPATH=. python3 -m pytest -q`, `node --check web/reports.js`, and `python3 analysis/analyze.py`. Demo instructor filters, four score bands, topic/question difficulty, PDF, and a student's own result. Verify PR #6 is reviewed and merged before final submission. Existing implementation commits include `feat(reports): filter results and explain score distribution`, `feat(web): add filtered analytics dashboard and PDF export`, and `feat(analysis): align synthetic score bands with live reports`.

## Final integration order

1. Bemnet, Amanuel Melkamu, Alazar and Alan each open their own PR after their code and tests pass. If two PRs touch `web/app.js` or `tests/test_components.py`, the later branch rebases or merges updated `main`, resolves the overlapping lines and reruns the full suite.
2. Review circle: Bemnet reviews Amanuel Melkamu, Amanuel Melkamu reviews Alazar, Alazar reviews Alan, Alan reviews Amanuael, and Amanuael reviews Bemnet. Review behavior, tests and the generated contract; leave a specific review comment.
3. Merge after checks pass. Record the five real author/PR links in the final report and slides. Run the six-component instructor → student → grade → report → notification flow on final `main`.
4. Rehearse five short demo segments, one per owner. Submit the report, slides, repository link and the required assignment evidence by 18 December 2026.
