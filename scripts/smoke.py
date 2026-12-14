"""Exercise the running Docker stack with disposable synthetic demo data."""
from datetime import datetime, timedelta, timezone
from uuid import uuid4

import httpx


BASE = "http://localhost:8080/api"


def call(client, method, service, path, token=None, body=None):
    headers = {"Authorization": f"Bearer {token}"} if token else {}
    response = client.request(method, f"{BASE}/{service}{path}", headers=headers, json=body)
    response.raise_for_status()
    return response.json() if "json" in response.headers.get("content-type", "") else response.content


def main():
    with httpx.Client(timeout=10) as client:
        teacher = call(client, "POST", "auth", "/login", body={"email": "instructor@example.test", "password": "Teacher123!"})["access_token"]
        email = f"demo-{uuid4().hex[:8]}@example.test"
        call(client, "POST", "auth", "/register", body={"name": "Synthetic Student", "email": email, "password": "DemoPass123!"})
        student = call(client, "POST", "auth", "/login", body={"email": email, "password": "DemoPass123!"})["access_token"]
        question = call(client, "POST", "bank", "/questions", teacher,
                        {"prompt": "Which component provides an interface?", "options": ["Provider", "Consumer", "Neither"], "correct_index": 0, "topic": "Component models"})
        now = datetime.now(timezone.utc)
        exam = call(client, "POST", "exam", "/exams", teacher,
                    {"title": "Synthetic Smoke Test", "question_ids": [question["id"]],
                     "starts_at": (now-timedelta(minutes=1)).isoformat(), "ends_at": (now+timedelta(hours=1)).isoformat(),
                     "duration_minutes": 15, "pass_percent": 50})
        attempt = call(client, "POST", "exam", f"/exams/{exam['id']}/start", student)
        assert "correct_index" not in str(attempt)
        aid = attempt["attempt_id"]
        call(client, "PUT", "exam", f"/attempts/{aid}/answers", student, {"answers": {str(question["id"]): 0}})
        grade = call(client, "POST", "exam", f"/attempts/{aid}/submit", student)
        assert grade["score"] == 1
        assert call(client, "GET", "reports", "/summary", teacher)["attempts"] >= 1
        assert call(client, "GET", "notifications", "/notifications", student)
        assert call(client, "GET", "reports", "/export.pdf", teacher).startswith(b"%PDF")
        print("Docker smoke test passed:", email, "score", grade["score"], "of", grade["total"])


if __name__ == "__main__":
    main()
