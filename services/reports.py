"""Results and question-analysis reports with PDF export."""
from io import BytesIO

from fastapi import Depends, FastAPI, HTTPException, Query
from fastapi.responses import StreamingResponse
from pydantic import BaseModel

from shared.core import connect, current_user, instructor, require_internal, utc_now

app = FastAPI(title="P12 Reports", version="1.0.0")


class Result(BaseModel):
    attempt_id: int
    exam_id: int
    exam_title: str
    instructor_id: int
    student_id: int
    score: int
    total: int
    percent: float
    passed: bool
    details: list[dict]


@app.on_event("startup")
def startup():
    with connect("reports") as db:
        db.execute("CREATE TABLE IF NOT EXISTS results (attempt_id INTEGER PRIMARY KEY, exam_id INTEGER NOT NULL, exam_title TEXT NOT NULL, instructor_id INTEGER NOT NULL, student_id INTEGER NOT NULL, score INTEGER NOT NULL, total INTEGER NOT NULL, percent REAL NOT NULL, passed INTEGER NOT NULL, submitted_at TEXT NOT NULL)")
        db.execute("CREATE TABLE IF NOT EXISTS question_results (attempt_id INTEGER NOT NULL, question_id INTEGER NOT NULL, topic TEXT NOT NULL, correct INTEGER NOT NULL, PRIMARY KEY(attempt_id,question_id))")


@app.post("/internal/results", status_code=201)
def record_result(data: Result, _=Depends(require_internal)):
    with connect("reports") as db:
        db.execute("INSERT OR IGNORE INTO results VALUES(?,?,?,?,?,?,?,?,?,?)",
                   (data.attempt_id, data.exam_id, data.exam_title, data.instructor_id, data.student_id,
                    data.score, data.total, data.percent, int(data.passed), utc_now().isoformat()))
        for item in data.details:
            db.execute("INSERT OR IGNORE INTO question_results VALUES(?,?,?,?)",
                       (data.attempt_id, item["question_id"], item["topic"], int(item["correct"])))
    return {"recorded": True}


def report_rows(user, exam_id=None):
    where = "instructor_id=?" if user["role"] == "instructor" else "student_id=?"
    args = [user["id"]]
    if exam_id is not None:
        where += " AND exam_id=?"
        args.append(exam_id)
    with connect("reports") as db:
        rows = db.execute(f"SELECT * FROM results WHERE {where} ORDER BY submitted_at DESC", args).fetchall()
    return [dict(row) for row in rows]


@app.get("/results")
def results(exam_id: int = None, user=Depends(current_user)):
    return report_rows(user, exam_id)


@app.get("/summary")
def summary(exam_id: int = None, user=Depends(current_user)):
    instructor(user)
    rows = report_rows(user, exam_id)
    attempts = [row["attempt_id"] for row in rows]
    analysis = []
    if attempts:
        with connect("reports") as db:
            analysis = [dict(row) for row in db.execute(
                f"SELECT question_id, topic, COUNT(*) AS attempts, SUM(correct) AS correct_count, ROUND(100.0*SUM(correct)/COUNT(*),1) AS success_rate FROM question_results WHERE attempt_id IN ({','.join('?' for _ in attempts)}) GROUP BY question_id,topic ORDER BY success_rate,question_id", attempts).fetchall()]
    return {"attempts": len(rows), "average_percent": round(sum(r["percent"] for r in rows)/len(rows), 1) if rows else 0,
            "pass_rate": round(100*sum(r["passed"] for r in rows)/len(rows), 1) if rows else 0,
            "questions": analysis, "results": rows}


@app.get("/export.pdf")
def export_pdf(exam_id: int = None, user=Depends(current_user)):
    from reportlab.lib.pagesizes import A4
    from reportlab.pdfgen import canvas
    rows = report_rows(user, exam_id)
    buffer = BytesIO()
    pdf = canvas.Canvas(buffer, pagesize=A4)
    def heading():
        pdf.setFont("Helvetica-Bold", 16)
        pdf.drawString(48, 790, "P12 Exam Results")
        pdf.setFont("Helvetica", 9)
        pdf.drawString(48, 770, f"Generated {utc_now().date().isoformat()} | {user['role'].title()} report")
        pdf.line(48, 758, 548, 758)
    heading()
    y = 735
    pdf.setFont("Helvetica", 9)
    for row in rows:
        if y < 60:
            pdf.showPage()
            heading()
            y = 735
            pdf.setFont("Helvetica", 9)
        title = row["exam_title"][:42]
        pdf.drawString(48, y, f"{title} | Student #{row['student_id']} | {row['score']}/{row['total']} ({row['percent']}%) | {'PASS' if row['passed'] else 'FAIL'}")
        y -= 18
    if not rows:
        pdf.drawString(48, y, "No results match the selected filter.")
    pdf.save()
    buffer.seek(0)
    return StreamingResponse(buffer, media_type="application/pdf", headers={"Content-Disposition": "attachment; filename=exam-results.pdf"})
