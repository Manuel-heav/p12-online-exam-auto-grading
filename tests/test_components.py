from datetime import datetime, timedelta, timezone

from fastapi import Header
from fastapi.testclient import TestClient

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


def test_grading_rules():
    questions = [{"id": 1, "topic": "Interfaces", "correct_index": 1},
                 {"id": 2, "topic": "Reuse", "correct_index": 0}]
    result = grading.grade(questions, {"1": 1})
    assert result["score"] == 1
    assert result["total"] == 2
    assert result["percent"] == 50.0
    assert result["details"][1]["selected_index"] is None


def test_integrated_exam_flow(monkeypatch, tmp_path):
    """Contract path: auth -> bank -> exam -> grading -> report + notification."""
    monkeypatch.setenv("DATA_DIR", str(tmp_path))
    monkeypatch.setenv("TOKEN_SECRET", "test-token-secret")
    monkeypatch.setenv("SERVICE_KEY", "test-service-key")

    def verify_locally(authorization: str = Header(default="")):
        return auth.verify_endpoint(authorization)

    for app in (bank.app, exam.app, reports.app, notifications.app):
        app.dependency_overrides[current_user] = verify_locally

    clients = {}
    from contextlib import ExitStack
    with ExitStack() as stack:
        for name, app in (("auth", auth.app), ("bank", bank.app), ("grading", grading.app),
                          ("exam", exam.app), ("reports", reports.app), ("notifications", notifications.app)):
            clients[name] = stack.enter_context(TestClient(app))

        def local_call(service, path, method="GET", payload=None):
            response = clients[service].request(method, path, json=payload,
                                                  headers={"X-Service-Key": "test-service-key"})
            assert response.status_code < 400, (service, response.text)
            return response.json()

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
        assert clients["exam"].put(f"/attempts/{aid}/answers", headers=student, json={"answers": {str(q["id"]): 1}}).status_code == 200
        result = clients["exam"].post(f"/attempts/{aid}/submit", headers=student)
        assert result.status_code == 200, result.text
        assert result.json()["score"] == 1
        assert result.json()["passed"] is True
        assert clients["exam"].put(f"/attempts/{aid}/answers", headers=student, json={"answers": {}}).status_code == 409
        assert clients["reports"].get("/summary", headers=teacher).json()["pass_rate"] == 100
        assert len(clients["reports"].get("/results", headers=student).json()) == 1
        assert len(clients["notifications"].get("/notifications", headers=student).json()) == 1
        assert clients["exam"].post(f"/attempts/{aid}/submit", headers=student).status_code == 200
        assert len(clients["notifications"].get("/notifications", headers=student).json()) == 1
        assert clients["reports"].get("/export.pdf", headers=teacher).content.startswith(b"%PDF")

    for app in (bank.app, exam.app, reports.app, notifications.app):
        app.dependency_overrides.clear()
