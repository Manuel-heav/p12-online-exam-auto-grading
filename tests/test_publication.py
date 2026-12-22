from datetime import timedelta

import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient

from services import bank, exam, grading

TEACHER = {"id": 7, "role": "instructor"}
STUDENT = {"id": 8, "role": "student"}
QUESTION = bank.Question(prompt="Which answer?", options=["One", "Two"], correct_index=1, topic="Demo")


@pytest.fixture
def system(monkeypatch, tmp_path):
    monkeypatch.setenv("DATA_DIR", str(tmp_path))
    monkeypatch.setenv("SERVICE_KEY", "fixture")
    with TestClient(bank.app) as questions, TestClient(exam.app) as exams, TestClient(grading.app) as grades:
        def call(service, path, method="GET", payload=None):
            if service in ("reports", "notifications"):
                return {}
            client = {"bank": questions, "exam": exams, "grading": grades}[service]
            response = client.request(method, path, json=payload, headers={"X-Service-Key": "fixture"})
            if response.status_code >= 400:
                raise HTTPException(response.status_code, response.json()["detail"])
            return response.json()

        for module in (bank, exam, grading):
            monkeypatch.setattr(module, "service_call", call)
        yield bank.create_question(QUESTION, TEACHER)["id"]


def publish(*ids):
    now = exam.utc_now()
    schedule = exam.ExamCreate(title="Quiz", question_ids=ids, starts_at=now - timedelta(minutes=1),
                               ends_at=now + timedelta(hours=1), duration_minutes=10)
    return exam.create_exam(schedule, TEACHER)["id"]


def test_published_key_survives_edit_archive_and_resume(system):
    qid = system
    eid = publish(qid)
    aid = exam.start_exam(eid, STUDENT)["attempt_id"]
    exam.save_answers(aid, exam.SaveAnswers(answers={str(qid): 1}), STUDENT)
    with pytest.raises(HTTPException) as rejected:
        bank.update_question(qid, QUESTION.model_copy(update={"correct_index": 0, "prompt": "Changed?"}), TEACHER)
    assert rejected.value.status_code == 409
    bank.archive_question(qid, TEACHER)
    resumed = exam.start_exam(eid, STUDENT)
    assert resumed["questions"][0]["prompt"] == QUESTION.prompt
    assert "correct_index" not in resumed["questions"][0]
    assert exam.submit_attempt(aid, STUDENT)["score"] == 1


def test_archived_question_rejects_entire_publication(system):
    active = bank.create_question(QUESTION, TEACHER)["id"]
    bank.archive_question(system, TEACHER)
    with pytest.raises(HTTPException) as rejected:
        publish(active, system)
    assert rejected.value.status_code == 409
    assert exam.list_exams(TEACHER) == []
    assert bank.update_question(active, QUESTION, TEACHER)["id"] == active


def test_migrated_questions_preserve_old_exams(system):
    free = bank.create_question(QUESTION, TEACHER)["id"]
    publish(system)
    with bank.connect("bank") as db:
        db.execute("UPDATE questions SET published=NULL")
    with pytest.raises(HTTPException) as rejected:
        bank.update_question(system, QUESTION, TEACHER)
    assert rejected.value.status_code == 409
    assert bank.update_question(free, QUESTION, TEACHER)["id"] == free
