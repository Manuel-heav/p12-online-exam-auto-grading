"""Auto-grading component: deterministic scoring from server-side answer keys."""
from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException
from pydantic import BaseModel, Field

from shared.core import require_internal, service_call

app = FastAPI(title="P12 Auto-Grading", version="1.0.0")


class Submission(BaseModel):
    question_ids: list[int]
    answers: dict[str, Annotated[int, Field(strict=True, ge=0)]] = Field(
        description="Question IDs mapped to zero-based option indexes. Omit unanswered questions."
    )


def grade(questions, answers):
    option_counts = {str(question["id"]): len(question["options"]) for question in questions}
    for question_id, selected in answers.items():
        if (question_id not in option_counts or type(selected) is not int
                or not 0 <= selected < option_counts[question_id]):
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


@app.post("/internal/grade")
def grade_submission(data: Submission, _=Depends(require_internal)):
    if not data.question_ids or len(set(data.question_ids)) != len(data.question_ids):
        raise HTTPException(422, "Unique question IDs required")
    questions = service_call("bank", "/internal/questions", "POST", data.question_ids)
    return grade(questions, data.answers)
