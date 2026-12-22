"""Exam scheduler and attempt component with server-enforced timing and autosave."""
import json
from datetime import datetime, timedelta, timezone

from fastapi import Depends, FastAPI, HTTPException
from pydantic import BaseModel, Field

from shared.core import connect, current_user, instructor, require_internal, service_call, utc_now

app = FastAPI(title="P12 Exams", version="1.0.0")


class ExamCreate(BaseModel):
    title: str = Field(min_length=3, max_length=120)
    question_ids: list[int] = Field(min_length=1)
    starts_at: datetime
    ends_at: datetime
    duration_minutes: int = Field(ge=1, le=180)
    pass_percent: int = Field(default=50, ge=0, le=100)


class SaveAnswers(BaseModel):
    answers: dict[str, int]


class AttemptView(BaseModel):
    attempt_id: int
    exam: dict
    deadline_at: str = Field(description="The server-enforced deadline as an ISO 8601 timestamp.")
    expired: bool = Field(description="Whether the server clock has reached the attempt deadline.")
    answers: dict[str, int]
    submitted: bool
    result: dict | None
    questions: list[dict]


@app.on_event("startup")
def startup():
    with connect("exam") as db:
        db.execute("CREATE TABLE IF NOT EXISTS exams (id INTEGER PRIMARY KEY, instructor_id INTEGER NOT NULL, title TEXT NOT NULL, question_ids TEXT NOT NULL, starts_at TEXT NOT NULL, ends_at TEXT NOT NULL, duration_minutes INTEGER NOT NULL, pass_percent INTEGER NOT NULL)")
        db.execute("CREATE TABLE IF NOT EXISTS attempts (id INTEGER PRIMARY KEY, exam_id INTEGER NOT NULL, student_id INTEGER NOT NULL, started_at TEXT NOT NULL, deadline_at TEXT NOT NULL, answers TEXT NOT NULL DEFAULT '{}', submitted_at TEXT, result TEXT, report_sent INTEGER NOT NULL DEFAULT 0, notice_sent INTEGER NOT NULL DEFAULT 0, UNIQUE(exam_id,student_id), FOREIGN KEY(exam_id) REFERENCES exams(id))")
        columns = {row[1] for row in db.execute("PRAGMA table_info(attempts)")}
        for field in ("report_sent", "notice_sent"):
            if field not in columns:
                db.execute(f"ALTER TABLE attempts ADD COLUMN {field} INTEGER NOT NULL DEFAULT 0")


def normalized(value):
    if value.tzinfo is None:
        raise HTTPException(422, "Schedule times must include a timezone")
    return value.astimezone(timezone.utc)


def exam_dict(row):
    item = dict(row)
    item["question_ids"] = json.loads(item["question_ids"])
    return item


def get_exam(db, exam_id):
    row = db.execute("SELECT * FROM exams WHERE id=?", (exam_id,)).fetchone()
    if not row:
        raise HTTPException(404, "Exam not found")
    return exam_dict(row)


def get_attempt(db, attempt_id, user):
    row = db.execute("SELECT * FROM attempts WHERE id=? AND student_id=?", (attempt_id, user["id"])).fetchone()
    if not row:
        raise HTTPException(404, "Attempt not found")
    return dict(row)


def public_exam(exam):
    return {key: exam[key] for key in ("id", "title", "starts_at", "ends_at", "duration_minutes", "pass_percent")}


@app.get("/internal/question-usage/{question_id}", description="Check exam references for questions created before publication locks.")
def question_usage(question_id: int, _=Depends(require_internal)):
    with connect("exam") as db:
        used = db.execute(
            "SELECT 1 FROM exams, json_each(exams.question_ids) q WHERE q.value=? LIMIT 1",
            (question_id,),
        ).fetchone()
    return {"published": used is not None}


@app.post("/exams", status_code=201, responses={409: {"description": "An archived question was selected"}})
def create_exam(data: ExamCreate, user=Depends(current_user)):
    instructor(user)
    starts, ends = normalized(data.starts_at), normalized(data.ends_at)
    if starts >= ends or len(set(data.question_ids)) != len(data.question_ids):
        raise HTTPException(422, "Valid schedule and unique questions required")
    questions = service_call("bank", f"/internal/questions?publish_for={user['id']}", "POST", data.question_ids)
    if any(q["owner_id"] != user["id"] for q in questions):
        raise HTTPException(403, "Questions must belong to the instructor")
    with connect("exam") as db:
        cursor = db.execute("INSERT INTO exams(instructor_id,title,question_ids,starts_at,ends_at,duration_minutes,pass_percent) VALUES(?,?,?,?,?,?,?)",
                            (user["id"], data.title.strip(), json.dumps(data.question_ids), starts.isoformat(), ends.isoformat(), data.duration_minutes, data.pass_percent))
    return {"id": cursor.lastrowid, "title": data.title}


@app.get("/exams")
def list_exams(user=Depends(current_user)):
    with connect("exam") as db:
        if user["role"] == "instructor":
            rows = db.execute("SELECT * FROM exams WHERE instructor_id=? ORDER BY id DESC", (user["id"],)).fetchall()
        else:
            rows = db.execute("SELECT * FROM exams ORDER BY id DESC").fetchall()
    return [{**public_exam(exam_dict(row)), "question_count": len(json.loads(row["question_ids"]))} for row in rows]


@app.post("/exams/{exam_id}/start", response_model=AttemptView)
def start_exam(exam_id: int, user=Depends(current_user)):
    if user["role"] != "student":
        raise HTTPException(403, "Student role required")
    with connect("exam") as db:
        exam = get_exam(db, exam_id)
        existing = db.execute("SELECT * FROM attempts WHERE exam_id=? AND student_id=?", (exam_id, user["id"])).fetchone()
        if existing:
            return attempt_view(dict(existing), exam)
        now = utc_now()
        if not (datetime.fromisoformat(exam["starts_at"]) <= now < datetime.fromisoformat(exam["ends_at"])):
            raise HTTPException(409, "Exam is not currently open")
        deadline = min(now + timedelta(minutes=exam["duration_minutes"]), datetime.fromisoformat(exam["ends_at"]))
        db.execute("INSERT OR IGNORE INTO attempts(exam_id,student_id,started_at,deadline_at) VALUES(?,?,?,?)",
                   (exam_id, user["id"], now.isoformat(), deadline.isoformat()))
        attempt = dict(db.execute("SELECT * FROM attempts WHERE exam_id=? AND student_id=?", (exam_id, user["id"])).fetchone())
    return attempt_view(attempt, exam)


@app.get("/my-attempts")
def my_attempts(user=Depends(current_user)):
    if user["role"] != "student":
        raise HTTPException(403, "Student role required")
    with connect("exam") as db:
        rows = db.execute("SELECT a.id,a.exam_id,a.deadline_at,a.submitted_at,e.title FROM attempts a JOIN exams e ON a.exam_id=e.id WHERE a.student_id=? ORDER BY a.id DESC", (user["id"],)).fetchall()
    return [dict(row) for row in rows]


def attempt_view(attempt, exam):
    questions = service_call("bank", "/internal/questions", "POST", exam["question_ids"])
    safe = [{key: q[key] for key in ("id", "prompt", "options", "topic")} for q in questions]
    expired = utc_now() >= datetime.fromisoformat(attempt["deadline_at"])
    return {"attempt_id": attempt["id"], "exam": public_exam(exam),
            "deadline_at": attempt["deadline_at"], "expired": expired,
            "answers": json.loads(attempt["answers"]), "submitted": bool(attempt["submitted_at"]),
            "result": json.loads(attempt["result"]) if attempt["result"] else None, "questions": safe}


@app.get("/attempts/{attempt_id}", response_model=AttemptView)
def fetch_attempt(attempt_id: int, user=Depends(current_user)):
    with connect("exam") as db:
        attempt = get_attempt(db, attempt_id, user)
        exam = get_exam(db, attempt["exam_id"])
    return attempt_view(attempt, exam)


def validate_answers(answers, question_ids, questions):
    valid = {str(q["id"]): len(q["options"]) for q in questions}
    if any(key not in valid or not isinstance(value, int) or isinstance(value, bool) or value < 0 or value >= valid[key]
           for key, value in answers.items()):
        raise HTTPException(422, "Answers contain an unknown question or option")


@app.put("/attempts/{attempt_id}/answers")
def save_answers(attempt_id: int, data: SaveAnswers, user=Depends(current_user)):
    with connect("exam") as db:
        attempt = get_attempt(db, attempt_id, user)
        exam = get_exam(db, attempt["exam_id"])
        if user["role"] != "student":
            raise HTTPException(403, "Student role required")
        if attempt["submitted_at"]:
            raise HTTPException(409, "Attempt already submitted")
        if utc_now() >= datetime.fromisoformat(attempt["deadline_at"]):
            raise HTTPException(409, "Time expired; submit for grading")
        questions = service_call("bank", "/internal/questions", "POST", exam["question_ids"])
        validate_answers(data.answers, exam["question_ids"], questions)
        db.execute("UPDATE attempts SET answers=? WHERE id=?", (json.dumps(data.answers), attempt_id))
    return {"saved": True, "saved_at": utc_now().isoformat()}


@app.post("/attempts/{attempt_id}/submit")
def submit_attempt(attempt_id: int, user=Depends(current_user)):
    with connect("exam") as db:
        attempt = get_attempt(db, attempt_id, user)
        exam = get_exam(db, attempt["exam_id"])
        if attempt["result"]:
            graded = json.loads(attempt["result"])
        else:
            graded = service_call("grading", "/internal/grade", "POST",
                                  {"question_ids": exam["question_ids"], "answers": json.loads(attempt["answers"])})
            graded["passed"] = graded["percent"] >= exam["pass_percent"]
            db.execute("UPDATE attempts SET submitted_at=?,result=? WHERE id=? AND result IS NULL",
                       (utc_now().isoformat(), json.dumps(graded), attempt_id))
    if not attempt["report_sent"]:
        service_call("reports", "/internal/results", "POST",
                     {"attempt_id": attempt_id, "exam_id": exam["id"], "exam_title": exam["title"],
                      "instructor_id": exam["instructor_id"], "student_id": user["id"], **graded})
        with connect("exam") as db:
            db.execute("UPDATE attempts SET report_sent=1 WHERE id=?", (attempt_id,))
    if not attempt["notice_sent"]:
        service_call("notifications", "/internal/notify", "POST",
                     {"event_key": f"result:{attempt_id}", "user_id": user["id"], "title": "Exam graded",
                      "message": f"{exam['title']}: {graded['score']}/{graded['total']} ({graded['percent']}%)."})
        with connect("exam") as db:
            db.execute("UPDATE attempts SET notice_sent=1 WHERE id=?", (attempt_id,))
    return graded
