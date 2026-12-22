from datetime import date, datetime, timedelta, timezone

from fastapi import Header
from fastapi import HTTPException
from fastapi.testclient import TestClient
import pytest

from services import auth, bank, exam, grading, notifications, reports
from shared.core import current_user


def test_passwords_and_tokens(monkeypatch, tmp_path):
    monkeypatch.setenv("DATA_DIR", str(tmp_path))
    monkeypatch.setenv("TOKEN_SECRET", "test-token-secret")
    with TestClient(auth.app) as client:
        created = client.post("/register", json={"name": "Test Student", "email": "STUDENT@example.test", "password": "password123"})
        assert created.status_code == 201
        assert created.json()["role"] == "student"
        assert client.post("/register", json={"name": "Test Student", "email": "student@example.test", "password": "password123"}).status_code == 409
        assert client.post("/login", json={"email": "student@example.test", "password": "wrongpassword"}).status_code == 401
        token = client.post("/login", json={"email": "student@example.test", "password": "password123"}).json()["access_token"]
        assert client.get("/verify", headers={"Authorization": f"Bearer {token}"}).json()["role"] == "student"
        assert client.get("/verify", headers={"Authorization": f"Bearer {token}tampered"}).status_code == 401
        with auth.connect("auth") as db:
            db.execute("DELETE FROM users WHERE email=?", ("student@example.test",))
        assert client.get("/verify", headers={"Authorization": f"Bearer {token}"}).status_code == 401


def test_grading_rules():
    questions = [{"id": 1, "topic": "Interfaces", "options": ["A", "B"], "correct_index": 1},
                 {"id": 2, "topic": "Reuse", "options": ["A", "B"], "correct_index": 0}]
    result = grading.grade(questions, {"1": 1})
    assert result["score"] == 1
    assert result["total"] == 2
    assert result["percent"] == 50.0
    assert result["details"][1]["selected_index"] is None


@pytest.mark.parametrize(("answers", "status", "score"), [
    ({}, 200, 0),
    ({"1": 1}, 200, 1),
    ({"1": 0}, 200, 0),
    ({"2": 0}, 422, None),
    ({"1": -1}, 422, None),
    ({"1": 2}, 422, None),
    ({"1": True}, 422, None),
    ({"1": "1"}, 422, None),
    ({"1": 1.0}, 422, None),
    ({"1": None}, 422, None),
])
def test_grading_submission_validates_answers(monkeypatch, answers, status, score):
    question = {"id": 1, "topic": "Interfaces", "options": ["A", "B"], "correct_index": 1}
    monkeypatch.setattr(grading, "service_call", lambda *_: [question])
    monkeypatch.setenv("SERVICE_KEY", "test-service-key")
    with TestClient(grading.app) as client:
        response = client.post("/internal/grade", json={"question_ids": [1], "answers": answers},
                               headers={"X-Service-Key": "test-service-key"})
    assert response.status_code == status
    if status == 200:
        result = response.json()
        assert result["score"] == score
        assert result["total"] == 1
        assert result["percent"] == 100.0 * score
        assert result["details"][0]["selected_index"] == answers.get("1")


def test_question_bank_validation_and_owner(monkeypatch, tmp_path):
    monkeypatch.setenv("DATA_DIR", str(tmp_path))
    bank.startup()
    teacher = {"id": 7, "role": "instructor"}
    invalid = bank.Question(prompt="What is a component?", options=["A", "B"], correct_index=2, topic="Design")
    with pytest.raises(HTTPException) as error:
        bank.create_question(invalid, teacher)
    assert error.value.status_code == 422
    valid = invalid.model_copy(update={"correct_index": 1})
    created = bank.create_question(valid, teacher)
    assert len(bank.list_questions(teacher)) == 1
    assert bank.list_questions({"id": 8, "role": "instructor"}) == []
    assert created["correct_index"] == 1


def test_question_edit_filter_and_archive(monkeypatch, tmp_path):
    monkeypatch.setenv("DATA_DIR", str(tmp_path))
    owner = {"id": 7, "role": "instructor"}
    other = {"id": 8, "role": "instructor"}
    student = {"id": 9, "role": "student"}

    def test_user(authorization: str = Header()):
        return {"owner": owner, "other": other, "student": student}[authorization]

    monkeypatch.setitem(bank.app.dependency_overrides, current_user, test_user)
    teacher = {"Authorization": "owner"}
    peer = {"Authorization": "other"}
    learner = {"Authorization": "student"}
    data = {"prompt": "What is a component?", "options": ["A", "B"], "correct_index": 1, "topic": "Design"}

    with TestClient(bank.app) as client:
        created = client.post("/questions", json=data, headers=teacher)
        assert created.status_code == 201
        question_id = created.json()["id"]
        path = f"/questions/{question_id}"
        assert client.post("/questions", json={**data, "topic": "Reuse"}, headers=teacher).status_code == 201
        assert client.post("/questions", json=data, headers=peer).status_code == 201
        changed = {
            "prompt": "Which component is reusable?",
            "options": ["First", "Second", "Third", "Fourth", "Fifth", "Sixth"],
            "correct_index": 5,
            "topic": "Design",
        }

        assert client.get("/questions", headers=learner).status_code == 403
        assert client.put(path, json=changed, headers=learner).status_code == 403
        assert client.post(f"{path}/archive", headers=learner).status_code == 403
        assert client.post("/internal/questions", json=[question_id], headers=learner).status_code == 403
        assert client.put(path, json=changed, headers=peer).status_code == 404
        assert client.post(f"{path}/archive", headers=peer).status_code == 404
        for invalid in (
            {**changed, "options": ["A"], "correct_index": 0},
            {**changed, "options": ["A"] * 7},
            {**changed, "options": ["A", " ", "B"], "correct_index": 2},
            {**changed, "correct_index": 6},
            {**changed, "correct_index": -1},
            {**changed, "prompt": "     "},
            {**changed, "topic": "  "},
        ):
            assert client.put(path, json=invalid, headers=teacher).status_code == 422

        filtered = client.get("/questions", params={"topic": " design "}, headers=teacher)
        assert filtered.json() == [{"id": question_id, "owner_id": owner["id"], **data}]
        assert client.get("/questions", params={"topic": "des"}, headers=teacher).json() == []
        edited = client.put(path, json=changed, headers=teacher)
        assert edited.status_code == 200
        assert edited.json() == {"id": question_id, **changed}
        filtered = client.get("/questions", params={"topic": "DESIGN"}, headers=teacher)
        assert filtered.json() == [{"id": question_id, "owner_id": owner["id"], **changed}]

        archived = client.post(f"{path}/archive", headers=teacher)
        assert archived.status_code == 200
        assert archived.json() == {"archived": True}
        assert client.post(f"{path}/archive", headers=teacher).status_code == 404
        assert client.put(path, json=data, headers=teacher).status_code == 404
        assert client.get("/questions", params={"topic": "design"}, headers=teacher).json() == []
        assert [row["topic"] for row in client.get("/questions", headers=teacher).json()] == ["Reuse"]


def test_question_archive_migrates_existing_rows(monkeypatch, tmp_path):
    monkeypatch.setenv("DATA_DIR", str(tmp_path))
    with bank.connect("bank") as db:
        db.execute(
            "CREATE TABLE questions (id INTEGER PRIMARY KEY, owner_id INTEGER NOT NULL, prompt TEXT NOT NULL, "
            "options TEXT NOT NULL, correct_index INTEGER NOT NULL, topic TEXT NOT NULL)"
        )
        db.execute(
            "INSERT INTO questions VALUES (?, ?, ?, ?, ?, ?)",
            (42, 7, "What is a component?", '["A", "B"]', 1, "Design"),
        )

    owner = {"id": 7, "role": "instructor"}
    bank.startup()
    assert [question["id"] for question in bank.list_questions(owner)] == [42]
    assert bank.archive_question(42, owner) == {"archived": True}
    bank.startup()
    assert bank.list_questions(owner) == []
    assert bank.internal_questions([42], None)[0]["correct_index"] == 1


def test_exam_deadline_and_answer_rules():
    with pytest.raises(HTTPException) as error:
        exam.normalized(datetime(2026, 12, 14, 12, 0))
    assert error.value.status_code == 422
    questions = [{"id": 3, "options": ["A", "B"]}]
    exam.validate_answers({"3": 1}, [3], questions)
    with pytest.raises(HTTPException) as error:
        exam.validate_answers({"3": 2}, [3], questions)
    assert error.value.status_code == 422
    with pytest.raises(HTTPException):
        exam.validate_answers({"99": 0}, [3], questions)


def test_notification_event_is_idempotent(monkeypatch, tmp_path):
    monkeypatch.setenv("DATA_DIR", str(tmp_path))
    notifications.startup()
    event = notifications.Notice(event_key="result:42", user_id=3, title="Graded", message="Done")
    first = notifications.notify(event, None)
    second = notifications.notify(event, None)
    assert first == second
    with notifications.connect("notifications") as db:
        assert db.execute("SELECT COUNT(*) FROM notices").fetchone()[0] == 1


def test_report_scope_and_question_rate(monkeypatch, tmp_path):
    monkeypatch.setenv("DATA_DIR", str(tmp_path))
    reports.startup()
    for attempt_id, instructor_id, student_id, correct in [(1, 7, 3, True), (2, 8, 4, False)]:
        reports.record_result(reports.Result(attempt_id=attempt_id, exam_id=1, exam_title="Demo",
            instructor_id=instructor_id, student_id=student_id, score=int(correct), total=1,
            percent=100.0 if correct else 0.0, passed=correct,
            details=[{"question_id": 10, "topic": "Components", "correct": correct}]), None)
    own = reports.summary(user={"id": 7, "role": "instructor"})
    assert own["attempts"] == 1
    assert own["questions"][0]["success_rate"] == 100.0
    assert own["topics"][0]["success_rate"] == 100.0
    assert own["score_bands"][-1]["count"] == 1
    today = datetime.now(timezone.utc).date()
    assert reports.summary(exam_id=1, from_date=today, to_date=today,
                           user={"id": 7, "role": "instructor"})["attempts"] == 1
    assert reports.summary(to_date=today-timedelta(days=1),
                           user={"id": 7, "role": "instructor"})["attempts"] == 0
    with pytest.raises(HTTPException) as error:
        reports.summary(from_date=today, to_date=today-timedelta(days=1),
                        user={"id": 7, "role": "instructor"})
    assert error.value.status_code == 422
    assert len(reports.results(user={"id": 3, "role": "student"})) == 1
    assert reports.results(user={"id": 5, "role": "student"}) == []


@pytest.mark.parametrize("lose_notification_response", [False, True], ids=["normal", "delivery-retry"])
def test_integrated_exam_flow(monkeypatch, tmp_path, lose_notification_response):
    """Contract path: auth -> bank -> exam -> grading -> report + notification."""
    monkeypatch.setenv("DATA_DIR", str(tmp_path))
    monkeypatch.setenv("TOKEN_SECRET", "test-token-secret")
    monkeypatch.setenv("SERVICE_KEY", "test-service-key")

    def verify_locally(authorization: str = Header(default="")):
        return auth.verify_endpoint(authorization)

    for app in (bank.app, exam.app, reports.app, notifications.app):
        monkeypatch.setitem(app.dependency_overrides, current_user, verify_locally)

    clients = {}
    delivery_calls = []
    notice_id = None
    from contextlib import ExitStack
    with ExitStack() as stack:
        for name, app in (("auth", auth.app), ("bank", bank.app), ("grading", grading.app),
                          ("exam", exam.app), ("reports", reports.app), ("notifications", notifications.app)):
            clients[name] = stack.enter_context(TestClient(app))

        def local_call(service, path, method="GET", payload=None):
            nonlocal notice_id
            response = clients[service].request(method, path, json=payload,
                                                  headers={"X-Service-Key": "test-service-key"})
            assert response.status_code < 400, (service, response.text)
            body = response.json()
            if service in {"grading", "reports", "notifications"}:
                delivery_calls.append(service)
            if service == "notifications" and notice_id is None:
                notice_id = body["id"]
                if lose_notification_response:
                    raise HTTPException(503, "Notification response was lost")
            return body

        monkeypatch.setattr(exam, "service_call", local_call)
        monkeypatch.setattr(grading, "service_call", local_call)
        instructor_token = clients["auth"].post("/login", json={"email": "instructor@example.test", "password": "Teacher123!"}).json()["access_token"]
        clients["auth"].post("/register", json={"name": "A Student", "email": "student@example.test", "password": "password123"})
        student_token = clients["auth"].post("/login", json={"email": "student@example.test", "password": "password123"}).json()["access_token"]
        teacher = {"Authorization": f"Bearer {instructor_token}"}
        student = {"Authorization": f"Bearer {student_token}"}
        assert clients["bank"].post("/questions", headers=student, json={"prompt": "Which interface is provided?", "options": ["Required", "Provided"], "correct_index": 1, "topic": "Interfaces"}).status_code == 403
        q = clients["bank"].post("/questions", headers=teacher, json={"prompt": "Which interface is provided?", "options": ["Required", "Provided"], "correct_index": 1, "topic": "Interfaces"}).json()
        now = datetime.now(timezone.utc)
        created = clients["exam"].post("/exams", headers=teacher, json={"title": "Interface Quiz", "question_ids": [q["id"]], "starts_at": (now-timedelta(minutes=1)).isoformat(), "ends_at": (now+timedelta(hours=1)).isoformat(), "duration_minutes": 15, "pass_percent": 50})
        assert created.status_code == 201, created.text
        exam_id = created.json()["id"]
        attempt = clients["exam"].post(f"/exams/{exam_id}/start", headers=student).json()
        assert "correct_index" not in str(attempt)
        aid = attempt["attempt_id"]
        archived = clients["bank"].post(f"/questions/{q['id']}/archive", headers=teacher)
        assert archived.status_code == 200
        assert clients["bank"].get("/questions", headers=teacher).json() == []
        resumed = clients["exam"].get(f"/attempts/{aid}", headers=student).json()
        assert resumed["questions"] == [{"id": q["id"], "prompt": q["prompt"], "options": q["options"], "topic": q["topic"]}]
        assert clients["exam"].put(f"/attempts/{aid}/answers", headers=student, json={"answers": {str(q["id"]): 1}}).status_code == 200
        result = clients["exam"].post(f"/attempts/{aid}/submit", headers=student)
        if lose_notification_response:
            assert result.status_code == 503
            saved = clients["exam"].get(f"/attempts/{aid}", headers=student).json()
            assert saved["submitted"] is True
            assert saved["result"]["score"] == 1
            assert delivery_calls == ["grading", "reports", "notifications"]
            result = clients["exam"].post(f"/attempts/{aid}/submit", headers=student)
            assert result.json() == saved["result"]
            assert delivery_calls == ["grading", "reports", "notifications", "notifications"]
        assert result.status_code == 200, result.text
        assert result.json()["score"] == 1
        assert result.json()["passed"] is True
        history = clients["exam"].get(f"/attempts/{aid}", headers=student).json()
        assert history["submitted"] is True
        assert history["questions"] == resumed["questions"]
        assert clients["exam"].put(f"/attempts/{aid}/answers", headers=student, json={"answers": {}}).status_code == 409
        assert clients["reports"].get("/summary", headers=teacher).json()["pass_rate"] == 100
        assert len(clients["reports"].get("/results", headers=student).json()) == 1
        notices = clients["notifications"].get("/notifications", headers=student).json()
        assert [notice["id"] for notice in notices] == [notice_id]
        assert notices[0]["read"] == 0
        read_path = f"/notifications/{notice_id}/read"
        assert clients["notifications"].post(read_path, headers=teacher).json() == {"updated": False}
        assert clients["notifications"].get("/notifications", headers=student).json()[0]["read"] == 0
        assert clients["notifications"].post(read_path, headers=student).json() == {"updated": True}
        assert clients["notifications"].get("/notifications", headers=student).json()[0]["read"] == 1
        assert clients["exam"].post(f"/attempts/{aid}/submit", headers=student).status_code == 200
        notices = clients["notifications"].get("/notifications", headers=student).json()
        assert [notice["id"] for notice in notices] == [notice_id]
        assert notices[0]["read"] == 1
        assert clients["reports"].get("/export.pdf", headers=teacher).content.startswith(b"%PDF")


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


def test_attempt_expiry_and_resume(monkeypatch, tmp_path):
    monkeypatch.setenv("DATA_DIR", str(tmp_path))
    exam.startup()
    now = datetime(2026, 12, 18, 12, tzinfo=timezone.utc)
    opens_at = now + timedelta(minutes=1)
    closes_at = now + timedelta(minutes=5)
    monkeypatch.setattr(exam, "utc_now", lambda: now)
    student = {"id": 3, "role": "student"}
    other_student = {"id": 4, "role": "student"}
    question = {"id": 10, "owner_id": 7, "prompt": "What is a component?",
                "options": ["A", "B"], "topic": "Design", "correct_index": 1}
    calls = []

    def local_call(service, path, method, payload):
        calls.append(service)
        if service == "bank":
            assert payload == [10]
            return [question]
        if service == "grading":
            assert payload == {"question_ids": [10], "answers": {"10": 1}}
            return grading.grade([question], payload["answers"])
        assert service in {"reports", "notifications"}

    monkeypatch.setattr(exam, "service_call", local_call)
    schedule = exam.ExamCreate(title="Demo", question_ids=[10], starts_at=opens_at,
                               ends_at=closes_at, duration_minutes=15)
    exam_id = exam.create_exam(schedule, {"id": 7, "role": "instructor"})["id"]
    with pytest.raises(HTTPException) as early:
        exam.start_exam(exam_id, student)
    assert early.value.status_code == 409

    now = opens_at
    attempt = exam.start_exam(exam_id, student)
    attempt_id = attempt["attempt_id"]
    assert attempt["expired"] is False
    assert attempt["deadline_at"] == closes_at.isoformat()
    assert "correct_index" not in attempt["questions"][0]
    answers = exam.SaveAnswers(answers={"10": 1})
    assert exam.save_answers(attempt_id, answers, student) == {
        "saved": True, "saved_at": now.isoformat(),
    }
    resumed = exam.fetch_attempt(attempt_id, student)
    assert resumed["answers"] == answers.answers
    assert exam.start_exam(exam_id, student) == resumed

    with pytest.raises(HTTPException) as wrong_role:
        exam.save_answers(attempt_id, answers, {"id": student["id"], "role": "instructor"})
    assert wrong_role.value.status_code == 403
    for action in (exam.fetch_attempt, exam.submit_attempt):
        with pytest.raises(HTTPException) as wrong_student:
            action(attempt_id, other_student)
        assert wrong_student.value.status_code == 404
    with pytest.raises(HTTPException) as wrong_student_save:
        exam.save_answers(attempt_id, answers, other_student)
    assert wrong_student_save.value.status_code == 404

    now = closes_at
    expired = exam.fetch_attempt(attempt_id, student)
    assert expired["expired"] is True
    assert exam.start_exam(exam_id, student) == expired
    with pytest.raises(HTTPException) as late_start:
        exam.start_exam(exam_id, other_student)
    assert late_start.value.status_code == 409
    with pytest.raises(HTTPException) as late_save:
        exam.save_answers(attempt_id, exam.SaveAnswers(answers={"10": 0}), student)
    assert late_save.value.status_code == 409
    result = exam.submit_attempt(attempt_id, student)
    assert result["score"] == 1
    assert exam.submit_attempt(attempt_id, student) == result
    assert [service for service in calls if service != "bank"] == [
        "grading", "reports", "notifications",
    ]
