"""Question bank component: instructor-managed, reusable multiple-choice items."""
import json

from fastapi import Depends, FastAPI, HTTPException
from pydantic import BaseModel, Field

from shared.core import connect, current_user, instructor, require_internal

app = FastAPI(title="P12 Question Bank", version="1.0.0")


class Question(BaseModel):
    prompt: str = Field(min_length=5, max_length=1000)
    options: list[str] = Field(min_length=2, max_length=6)
    correct_index: int = Field(ge=0)
    topic: str = Field(min_length=2, max_length=80)


@app.on_event("startup")
def startup():
    with connect("bank") as db:
        db.execute("CREATE TABLE IF NOT EXISTS questions (id INTEGER PRIMARY KEY, owner_id INTEGER NOT NULL, prompt TEXT NOT NULL, options TEXT NOT NULL, correct_index INTEGER NOT NULL, topic TEXT NOT NULL)")


@app.post("/questions", status_code=201)
def create_question(data: Question, user=Depends(current_user)):
    instructor(user)
    if data.correct_index >= len(data.options) or any(not option.strip() for option in data.options):
        raise HTTPException(422, "A valid correct option and nonempty options are required")
    with connect("bank") as db:
        cursor = db.execute("INSERT INTO questions(owner_id,prompt,options,correct_index,topic) VALUES(?,?,?,?,?)",
                            (user["id"], data.prompt.strip(), json.dumps(data.options), data.correct_index, data.topic.strip()))
        return {"id": cursor.lastrowid, **data.model_dump()}


@app.get("/questions")
def list_questions(user=Depends(current_user)):
    instructor(user)
    with connect("bank") as db:
        rows = db.execute("SELECT * FROM questions WHERE owner_id=? ORDER BY id DESC", (user["id"],)).fetchall()
    return [serialize(row) for row in rows]


def serialize(row):
    return {"id": row["id"], "owner_id": row["owner_id"], "prompt": row["prompt"],
            "options": json.loads(row["options"]), "correct_index": row["correct_index"], "topic": row["topic"]}


@app.post("/internal/questions")
def internal_questions(ids: list[int], _=Depends(require_internal)):
    if not ids:
        raise HTTPException(422, "At least one question required")
    with connect("bank") as db:
        rows = db.execute(f"SELECT * FROM questions WHERE id IN ({','.join('?' for _ in ids)})", ids).fetchall()
    found = {row["id"]: serialize(row) for row in rows}
    if len(found) != len(set(ids)):
        raise HTTPException(404, "Question not found")
    return [found[id] for id in ids]
