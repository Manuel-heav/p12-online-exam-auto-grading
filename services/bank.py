"""Question bank component: instructor-managed, reusable multiple-choice items."""
import json

from fastapi import Depends, FastAPI, HTTPException
from pydantic import BaseModel, Field

from shared.core import connect, current_user, instructor, require_internal, service_call

app = FastAPI(title="P12 Question Bank", version="1.0.0")


class Question(BaseModel):
    prompt: str = Field(min_length=5, max_length=1000)
    options: list[str] = Field(min_length=2, max_length=6)
    correct_index: int = Field(ge=0)
    topic: str = Field(min_length=2, max_length=80)


@app.on_event("startup")
def startup():
    with connect("bank") as db:
        db.execute("BEGIN IMMEDIATE")
        db.execute("CREATE TABLE IF NOT EXISTS questions (id INTEGER PRIMARY KEY, owner_id INTEGER NOT NULL, prompt TEXT NOT NULL, options TEXT NOT NULL, correct_index INTEGER NOT NULL, topic TEXT NOT NULL)")
        columns = {row[1] for row in db.execute("PRAGMA table_info(questions)")}
        if "archived" not in columns:
            db.execute("ALTER TABLE questions ADD COLUMN archived INTEGER NOT NULL DEFAULT 0")
        if "published" not in columns:
            # NULL marks legacy rows. Check older exam references on their first edit.
            db.execute("ALTER TABLE questions ADD COLUMN published INTEGER")


def clean_question(data: Question) -> Question:
    prompt = data.prompt.strip()
    options = [option.strip() for option in data.options]
    topic = data.topic.strip()
    if data.correct_index >= len(options) or any(not option for option in options):
        raise HTTPException(422, "A valid correct option and nonempty options are required")
    if len(prompt) < 5 or len(topic) < 2:
        raise HTTPException(422, "The prompt needs at least 5 characters and the topic needs at least 2")
    return data.model_copy(update={"prompt": prompt, "options": options, "topic": topic})


@app.post("/questions", status_code=201)
def create_question(data: Question, user=Depends(current_user)):
    instructor(user)
    data = clean_question(data)
    with connect("bank") as db:
        cursor = db.execute("INSERT INTO questions(owner_id,prompt,options,correct_index,topic,published) VALUES(?,?,?,?,?,0)",
                            (user["id"], data.prompt, json.dumps(data.options), data.correct_index, data.topic))
        return {"id": cursor.lastrowid, **data.model_dump()}


@app.get("/questions", description="List the instructor's active questions, optionally filtered by an exact, case-insensitive topic.")
def list_questions(user=Depends(current_user), topic: str | None = None):
    instructor(user)
    topic = (topic or "").strip()
    with connect("bank") as db:
        if topic:
            rows = db.execute(
                "SELECT * FROM questions WHERE owner_id=? AND archived=0 "
                "AND lower(topic)=lower(?) ORDER BY id DESC", (user["id"], topic),
            ).fetchall()
        else:
            rows = db.execute(
                "SELECT * FROM questions WHERE owner_id=? AND archived=0 ORDER BY id DESC", (user["id"],),
            ).fetchall()
    return [serialize(row) for row in rows]


def serialize(row):
    return {"id": row["id"], "owner_id": row["owner_id"], "prompt": row["prompt"],
            "options": json.loads(row["options"]), "correct_index": row["correct_index"], "topic": row["topic"]}


@app.put("/questions/{question_id}",
         description="Update an active question owned by the instructor. Published questions are locked. Create a new question to revise one.",
         responses={403: {"description": "Instructor role required"}, 404: {"description": "Question not found"},
                    409: {"description": "Question used by a published exam"}})
def update_question(question_id: int, data: Question, user=Depends(current_user)):
    instructor(user)
    data = clean_question(data)
    with connect("bank") as db:
        db.execute("BEGIN IMMEDIATE")
        row = db.execute("SELECT published FROM questions WHERE id=? AND owner_id=? AND archived=0",
                         (question_id, user["id"])).fetchone()
        if row is None:
            raise HTTPException(404, "Question not found")
        locked = row["published"]
        if locked is None:
            locked = service_call("exam", f"/internal/question-usage/{question_id}")["published"]
        if locked:
            raise HTTPException(409, "Published questions are locked. Create a new question instead.")
        changed = db.execute(
            "UPDATE questions SET prompt=?,options=?,correct_index=?,topic=?,published=0 "
            "WHERE id=? AND owner_id=? AND archived=0",
            (data.prompt, json.dumps(data.options), data.correct_index, data.topic, question_id, user["id"]),
        ).rowcount
    if not changed:
        raise HTTPException(404, "Question not found")
    return {"id": question_id, **data.model_dump()}


@app.post("/questions/{question_id}/archive",
          description="Remove an owned question from the active list while retaining it for existing exams.",
          responses={403: {"description": "Instructor role required"}, 404: {"description": "Question not found"}})
def archive_question(question_id: int, user=Depends(current_user)) -> dict[str, bool]:
    instructor(user)
    with connect("bank") as db:
        changed = db.execute(
            "UPDATE questions SET archived=1 WHERE id=? AND owner_id=? AND archived=0",
            (question_id, user["id"]),
        ).rowcount
    if not changed:
        raise HTTPException(404, "Question not found")
    return {"archived": True}


@app.post("/internal/questions", description="Resolve IDs for existing exams, or atomically validate and lock active questions at publication.")
def internal_questions(ids: list[int], _=Depends(require_internal), publish_for: int | None = None):
    if not ids:
        raise HTTPException(422, "At least one question required")
    placeholders = ",".join("?" for _ in ids)
    with connect("bank") as db:
        if publish_for is not None:
            db.execute("BEGIN IMMEDIATE")
        rows = db.execute(f"SELECT * FROM questions WHERE id IN ({placeholders})", ids).fetchall()
        found = {row["id"]: serialize(row) for row in rows}
        if len(found) != len(set(ids)):
            raise HTTPException(404, "Question not found")
        if publish_for is not None:
            if any(row["owner_id"] != publish_for for row in rows):
                raise HTTPException(403, "Questions must belong to the instructor")
            if any(row["archived"] for row in rows):
                raise HTTPException(409, "An archived question was selected. Refresh the question list.")
            db.execute(f"UPDATE questions SET published=1 WHERE id IN ({placeholders})", ids)
        return [found[question_id] for question_id in ids]
