"""Create one presentation-ready exam and two synthetic student results."""
import os
from datetime import datetime, timedelta, timezone

import httpx

from smoke import call


QUESTIONS = [
    ("What does a provided interface describe?", ["Services a component offers", "Services it needs", "Its database schema", "Its deployment host"], 0, "Interfaces"),
    ("Which component owns the server-side answer key?", ["Web UI", "Question Bank", "Notifications", "Nginx"], 1, "Boundaries"),
    ("What does Docker Compose coordinate here?", ["Only unit tests", "Only PDF exports", "Service containers and volumes", "Question scoring"], 2, "Deployment"),
    ("Which measure helps identify a difficult question?", ["Container count", "Question success rate", "Token length", "Browser width"], 1, "Analysis"),
]


def demo_credentials():
    config = {}
    if os.path.exists(".env"):
        for line in open(".env"):
            if "=" in line and not line.startswith("#"):
                key, value = line.strip().split("=", 1)
                config[key] = value
    return (os.getenv("DEMO_INSTRUCTOR_EMAIL", config.get("DEMO_INSTRUCTOR_EMAIL", "instructor@example.test")),
            os.getenv("DEMO_INSTRUCTOR_PASSWORD", config.get("DEMO_INSTRUCTOR_PASSWORD", "Teacher123!")))


def main():
    with httpx.Client(timeout=10) as client:
        email, password = demo_credentials()
        teacher = call(client, "POST", "auth", "/login", body={"email": email, "password": password})["access_token"]
        existing = call(client, "GET", "exam", "/exams", teacher)
        if any(item["title"] == "SCD Component Design Demo" for item in existing):
            print("Presentation demo already exists")
            return
        ids = []
        for prompt, options, correct, topic in QUESTIONS:
            item = call(client, "POST", "bank", "/questions", teacher,
                        {"prompt": prompt, "options": options, "correct_index": correct, "topic": topic})
            ids.append(item["id"])
        now = datetime.now(timezone.utc)
        created = call(client, "POST", "exam", "/exams", teacher,
                       {"title": "SCD Component Design Demo", "question_ids": ids,
                        "starts_at": (now-timedelta(minutes=1)).isoformat(),
                        "ends_at": (now+timedelta(days=7)).isoformat(),
                        "duration_minutes": 20, "pass_percent": 50})
        for suffix, answers in (("a", [0, 1, 2, 1]), ("b", [3, 1, 0, 0])):
            student_email = f"sample.student.{suffix}@example.test"
            call(client, "POST", "auth", "/register", body={"name": f"Sample Student {suffix.upper()}",
                 "email": student_email, "password": "SamplePass123!"})
            token = call(client, "POST", "auth", "/login", body={"email": student_email,
                         "password": "SamplePass123!"})["access_token"]
            attempt = call(client, "POST", "exam", f"/exams/{created['id']}/start", token)
            call(client, "PUT", "exam", f"/attempts/{attempt['attempt_id']}/answers", token,
                 {"answers": {str(qid): choice for qid, choice in zip(ids, answers)}})
            grade = call(client, "POST", "exam", f"/attempts/{attempt['attempt_id']}/submit", token)
            print(student_email, grade["score"], "/", grade["total"])
        print("Demo ready at http://localhost:8080")


if __name__ == "__main__":
    main()
