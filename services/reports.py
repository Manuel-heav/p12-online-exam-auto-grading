"""Results and question-analysis reports with PDF export."""
from datetime import date
from html import escape
from io import BytesIO

from fastapi import Depends, FastAPI, HTTPException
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


def report_rows(user, exam_id=None, from_date: date = None, to_date: date = None):
    if from_date and to_date and from_date > to_date:
        raise HTTPException(422, "Start date must be on or before end date")
    where = "instructor_id=?" if user["role"] == "instructor" else "student_id=?"
    args = [user["id"]]
    if exam_id is not None:
        where += " AND exam_id=?"
        args.append(exam_id)
    if from_date:
        where += " AND substr(submitted_at,1,10)>=?"
        args.append(from_date.isoformat())
    if to_date:
        where += " AND substr(submitted_at,1,10)<=?"
        args.append(to_date.isoformat())
    with connect("reports") as db:
        rows = db.execute(f"SELECT * FROM results WHERE {where} ORDER BY submitted_at DESC", args).fetchall()
    return [dict(row) for row in rows]


@app.get("/results")
def results(exam_id: int = None, from_date: date = None, to_date: date = None,
            user=Depends(current_user)):
    return report_rows(user, exam_id, from_date, to_date)


@app.get("/summary")
def summary(exam_id: int = None, from_date: date = None, to_date: date = None,
            user=Depends(current_user)):
    instructor(user)
    rows = report_rows(user, exam_id, from_date, to_date)
    attempts = [row["attempt_id"] for row in rows]
    analysis = []
    topics = []
    if attempts:
        with connect("reports") as db:
            analysis = [dict(row) for row in db.execute(
                f"SELECT question_id, topic, COUNT(*) AS attempts, SUM(correct) AS correct_count, ROUND(100.0*SUM(correct)/COUNT(*),1) AS success_rate FROM question_results WHERE attempt_id IN ({','.join('?' for _ in attempts)}) GROUP BY question_id,topic ORDER BY success_rate,question_id", attempts).fetchall()]
            topics = [dict(row) for row in db.execute(
                f"SELECT topic, COUNT(*) AS responses, ROUND(100.0*SUM(correct)/COUNT(*),1) AS success_rate FROM question_results WHERE attempt_id IN ({','.join('?' for _ in attempts)}) GROUP BY topic ORDER BY success_rate,topic", attempts).fetchall()]
    bands = []
    for label, lower, upper in (("0-39%", 0, 40), ("40-59%", 40, 60),
                                ("60-79%", 60, 80), ("80-100%", 80, 101)):
        count = sum(lower <= row["percent"] < upper for row in rows)
        bands.append({"label": label, "count": count,
                      "share": round(100 * count / len(rows), 1) if rows else 0})
    return {"attempts": len(rows), "average_percent": round(sum(r["percent"] for r in rows)/len(rows), 1) if rows else 0,
            "pass_rate": round(100*sum(r["passed"] for r in rows)/len(rows), 1) if rows else 0,
            "score_bands": bands, "topics": topics, "questions": analysis, "results": rows}


@app.get("/export.pdf", response_class=StreamingResponse, responses={
    200: {"description": "Filtered results as a PDF document",
          "content": {"application/pdf": {"schema": {"type": "string", "format": "binary"}}}}
})
def export_pdf(exam_id: int = None, from_date: date = None, to_date: date = None,
               user=Depends(current_user)):
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
    rows = report_rows(user, exam_id, from_date, to_date)
    buffer = BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4, leftMargin=42, rightMargin=42,
                            topMargin=45, bottomMargin=42, title="ExamFlow Results")
    styles = getSampleStyleSheet()
    styles.add(ParagraphStyle(name="ReportTitle", parent=styles["Title"],
                              textColor=colors.HexColor("#17213E"), fontSize=20, leading=24))
    styles.add(ParagraphStyle(name="ReportSmall", parent=styles["BodyText"],
                              textColor=colors.HexColor("#62708A"), fontSize=9, leading=13))
    story = [Paragraph("ExamFlow / Results report", styles["ReportTitle"]), Spacer(1, 8)]
    filter_text = f"Generated {utc_now().date().isoformat()} UTC | {user['role'].title()} view"
    if exam_id is not None:
        filter_text += f" | Exam #{exam_id}"
    if from_date:
        filter_text += f" | From {from_date.isoformat()}"
    if to_date:
        filter_text += f" | Through {to_date.isoformat()}"
    story += [Paragraph(filter_text, styles["ReportSmall"]), Spacer(1, 20)]
    if user["role"] == "instructor":
        average = round(sum(row["percent"] for row in rows)/len(rows), 1) if rows else 0
        pass_rate = round(100*sum(row["passed"] for row in rows)/len(rows), 1) if rows else 0
        metrics = Table([["Submitted attempts", "Average score", "Pass rate"],
                         [str(len(rows)), f"{average}%", f"{pass_rate}%"]], colWidths=[170]*3)
        metrics.setStyle(TableStyle([("BACKGROUND", (0,0),(-1,0),colors.HexColor("#EDF1FF")),
                                     ("TEXTCOLOR",(0,0),(-1,0),colors.HexColor("#3D59DB")),
                                     ("FONTNAME",(0,0),(-1,-1),"Helvetica-Bold"),
                                     ("FONTSIZE",(0,0),(-1,0),8),
                                     ("FONTSIZE",(0,1),(-1,1),16),
                                     ("TOPPADDING",(0,0),(-1,-1),10),
                                     ("BOTTOMPADDING",(0,0),(-1,-1),10)]))
        story += [metrics, Spacer(1, 22)]
    story += [Paragraph("Result history", styles["Heading2"]), Spacer(1, 8)]
    headers = ["Exam", "Student", "Score", "Outcome", "Submitted (UTC)"]
    data = [headers]
    for row in rows:
        data.append([Paragraph(escape(row["exam_title"]), styles["BodyText"]),
                     f"#{row['student_id']}", f"{row['score']}/{row['total']} ({row['percent']}%)",
                     "PASS" if row["passed"] else "FAIL", row["submitted_at"][:10]])
    if not rows:
        data.append(["No results match these filters.", "", "", "", ""])
    results_table = Table(data, colWidths=[175, 55, 105, 65, 110], repeatRows=1)
    results_table.setStyle(TableStyle([("BACKGROUND",(0,0),(-1,0),colors.HexColor("#EDF1FF")),
                                      ("TEXTCOLOR",(0,0),(-1,0),colors.HexColor("#3D59DB")),
                                      ("VALIGN",(0,0),(-1,-1),"TOP"),
                                      ("ROWBACKGROUNDS",(0,1),(-1,-1),[colors.white,colors.HexColor("#F8F9FD")]),
                                      ("FONTSIZE",(0,0),(-1,-1),8),
                                      ("TOPPADDING",(0,0),(-1,-1),9),
                                      ("BOTTOMPADDING",(0,0),(-1,-1),9)]))
    story.append(results_table)
    doc.build(story)
    buffer.seek(0)
    return StreamingResponse(buffer, media_type="application/pdf", headers={"Content-Disposition": "attachment; filename=exam-results.pdf"})
