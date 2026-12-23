"""Generate the concise 10-page assignment report from editable source."""
from os import environ
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak, ListFlowable, ListItem

ROOT = Path(__file__).parent
BLUE = colors.HexColor("#304BC9")
INK = colors.HexColor("#1C2942")
MUTED = colors.HexColor("#59677E")
PALE = colors.HexColor("#EFF2FD")
styles = getSampleStyleSheet()
styles.add(ParagraphStyle(name="SectionP12", parent=styles["Heading1"], fontName="Helvetica-Bold", fontSize=19, leading=23, textColor=INK, spaceAfter=14))
styles.add(ParagraphStyle(name="SubP12", parent=styles["Heading2"], fontSize=11, leading=14, textColor=BLUE, spaceBefore=12, spaceAfter=6))
styles.add(ParagraphStyle(name="BodyP12", parent=styles["BodyText"], fontSize=9.4, leading=13.8, textColor=INK, spaceAfter=9))
styles.add(ParagraphStyle(name="SmallP12", parent=styles["BodyText"], fontSize=8.1, leading=11.5, textColor=INK, spaceAfter=6))
styles.add(ParagraphStyle(name="CaptionP12", parent=styles["BodyText"], fontSize=8, leading=11, textColor=MUTED, spaceAfter=7))
styles.add(ParagraphStyle(name="KickerP12", parent=styles["BodyText"], fontName="Helvetica-Bold", fontSize=9, leading=12, textColor=BLUE, spaceAfter=11))

def P(text, style="BodyP12"):
    return Paragraph(text, styles[style])

def title(number, name):
    return [P(f"SECTION {number:02d} / SWEG5107", "KickerP12"), P(name, "SectionP12")]

def bullets(items):
    return ListFlowable([ListItem(P(item, "BodyP12"), leftIndent=10) for item in items], bulletType="bullet", leftIndent=16, bulletFontName="Helvetica", bulletFontSize=8)

def table(headers, rows, widths=None):
    data = [[P(str(x), "SmallP12") for x in headers]] + [[P(str(x), "SmallP12") for x in row] for row in rows]
    t = Table(data, colWidths=widths, repeatRows=1, hAlign="LEFT")
    t.setStyle(TableStyle([("BACKGROUND", (0,0),(-1,0),PALE),("TEXTCOLOR",(0,0),(-1,0),BLUE),
        ("VALIGN",(0,0),(-1,-1),"TOP"),("BOTTOMPADDING",(0,0),(-1,-1),7),("TOPPADDING",(0,0),(-1,-1),7),
        ("LINEBELOW",(0,0),(-1,-1),.35,colors.HexColor("#DDE3F1")),("LEFTPADDING",(0,0),(-1,-1),6),("RIGHTPADDING",(0,0),(-1,-1),6)]))
    return t

story=[]
def page(content):
    if story: story.append(PageBreak())
    story.extend(content)

def cover_fonts():
    """Use the university template's serif typeface when available."""
    font_dir = environ.get("LIBERATION_SERIF_DIR")
    if not font_dir:
        return "Times-Roman", "Times-Bold"
    for weight in ("Regular", "Bold"):
        name = "LiberationSerif-" + weight
        pdfmetrics.registerFont(TTFont(name, str(Path(font_dir) / (name + ".ttf"))))
    return "LiberationSerif-Regular", "LiberationSerif-Bold"


def cover(canvas, doc):
    regular, bold = cover_fonts()
    ink = colors.HexColor("#151B24")
    navy = colors.HexColor("#1D3761")
    center = A4[0] / 2

    def centered(text, y, font, size, color=ink, spacing=0):
        canvas.setFont(font, size)
        canvas.setFillColor(color)
        canvas.drawCentredString(center, y, text, charSpace=spacing)

    canvas.saveState()
    canvas.drawImage(str(ROOT / "assets" / "aastu-logo.jpg"),
                     center - 197.275, 624.14, width=394.55, height=126.45)
    centered("COLLEGE OF ENGINEERING", 575.74, bold, 13)
    centered("DEPARTMENT OF SOFTWARE ENGINEERING", 553.09, bold, 13)
    centered("Software Component Design", 501.99, bold, 18)
    centered("SWEG5107 · Group Project P12", 475.99, regular, 15)
    centered("Online Exam and Auto-Grading System", 420.74, bold, 23, navy, 0.23)
    centered("Question banks, timed exams and performance reports", 394.89, regular, 13, navy)
    centered("Group Members", 334.69, bold, 17)
    members = ("Beimnet Tadesse", "Amanuel Melkamu", "Alazar Zemene", "Alan Sultan", "Amanuael Kebede")
    rows = [f"{i}.  {name}" for i, name in enumerate(members, start=1)]
    canvas.setFont(regular, 14)
    left = center - max(canvas.stringWidth(row, regular, 14) for row in rows) / 2
    for index, row in enumerate(rows):
        canvas.drawString(left, 308.79 - 22 * index, row)

    canvas.setFont(regular, 12)
    canvas.setFillColor(ink)
    canvas.drawRightString(A4[0] - 64.8, 164.69, "22 December 2026")
    canvas.drawRightString(A4[0] - 64.8, 147.24, "Addis Ababa, Ethiopia")
    canvas.restoreState()


# Reserve the unnumbered first page for the university cover.
page([Spacer(1, 1)])

page(title(1,"Project scope and user flows") + [
    P("The system supports two roles: instructors and students. An instructor builds a reusable question bank, publishes an exam with a start/end window, duration and pass threshold, then reviews scores and question difficulty. A student self-registers, starts an open exam, selects options, resumes an existing attempt, submits and sees the grade."),
    P("Four required features", "SubP12"),
    bullets(["Question bank and exam creation: multiple-choice questions with topic and correct option; instructor ownership is checked before an exam is published.",
             "Timed exam with autosave: start and deadline are stored on the server; answers are saved to the exam service as choices change.",
             "Automatic grading and notifications: Grading checks the saved choices against internal answer keys. Exam sends the result to Notifications.",
             "Results and question-analysis report: role-scoped results, mean score, pass rate, per-question success rate and PDF export."]),
    P("Out of scope for this small technical project", "SubP12"),
    P("Essay marking, payment, proctoring, large-scale concurrency, e-mail/SMS, question randomisation and production identity verification are excluded. Payment is optional for P12, so no payment adapter is required."),
    P("Acceptance journey", "SubP12"),
    P("Instructor login → create question → schedule exam → student registration and login → start attempt → save answers → submit → view result message → instructor report and PDF export."),
    P("Data policy", "SubP12"),
    P("The application demo and analysis use synthetic names and scores only. No real student records, exam results or money are required.")
])

page(title(2,"Tool plan and reuse") + [
    P("GitHub records feature branches, commits, pull requests, reviews and automated tests. The Google Colab notebook uses pandas and NumPy to analyze synthetic scores and question difficulty. Both links below open the project evidence."),
    P('<link href="https://github.com/Manuel-heav/p12-online-exam-auto-grading" color="#304BC9">GitHub repository</link>  /  <link href="https://colab.research.google.com/drive/1U27leDA53GC-xKcIcUxf5Wc0vemUztga" color="#304BC9">Executed Colab notebook</link>', "BodyP12"),
    table(["Tool", "Output", "Reason"], [
        ["GitHub", "Repository, branch/PR history, Actions CI", "Traceable member ownership and automated checks"],
        ["Python / Colab", "Notebook, 100 synthetic attempts, CSV/Excel summaries", "Explain score, pass-rate and difficulty calculations"]], [31*mm,68*mm,67*mm]),
    P("Reused components and selection criteria", "SubP12"),
    table(["Component", "Benefit", "Tradeoff / evaluation"], [
        ["FastAPI", "OpenAPI contracts and validation generated from typed routes", "Small learning curve; active documentation"],
        ["SQLite", "Separate zero-setup service data stores", "Good for demo scale, not a large concurrent deployment"],
        ["Docker Compose", "Six independent images plus Nginx", "Easy repeatable local demo"],
        ["ReportLab", "Server-side PDF report export", "Basic styling but no external document service"],
        ["pandas + NumPy", "Clear synthetic analysis pipeline", "Used offline; live report uses SQL aggregates"]], [32*mm,67*mm,67*mm]),
    P("Reuse was chosen for documentation quality, easy integration, reproducibility and fit to a four-day classroom schedule. Source links are listed on page 10.")
])

page(title(3,"Component responsibilities and interfaces") + [
    P("Every component has one primary responsibility, a provided HTTP interface and explicit required services. The six OpenAPI JSON files in <font color='#304BC9'>contracts/</font> are generated from the running FastAPI applications."),
    table(["Component", "Provided interface", "Required interface"], [
        ["Authentication", "POST /register, POST /login, GET /verify", "Auth SQLite store"],
        ["Question Bank", "Create, list, edit and archive questions. Resolve keys internally.", "Auth, Bank store and Exam for legacy question references"],
        ["Exam Scheduler & Attempts", "Manage exams, start, save, resume and submit attempts. Check question use internally.", "Auth, Bank, Grading, Reports, Notifications; Exam store"],
        ["Auto-Grading", "POST /internal/grade", "Question Bank answer keys"],
        ["Notifications", "Receive results, list notices and mark a notice as read", "Authentication /verify; Notice store"],
        ["Reports", "POST /internal/results, GET /results, GET /summary, GET /export.pdf", "Authentication /verify; Report store"]], [42*mm,66*mm,58*mm]),
    P("Contract example: grading", "SubP12"),
    P("Request: <font face='Courier'>question_ids: integer[]</font> and <font face='Courier'>answers: map&lt;question_id, option_index&gt;</font>. Response: score, total, percent and per-question details. Only internal callers with the shared service key can invoke grading. The student never supplies a score or the correct answer."),
    P("Roles", "SubP12"),
    P("The instructor may create bank items and exams and view class reports. The student may register, take one attempt per exam, view own results and notifications. Each public service verifies the signed bearer token with Authentication.")
])

page(title(4,"Architecture and UML component model") + [
    P("The editable UML ball-and-socket source is <font face='Courier'>docs/component-diagram.puml</font>. Parenthesised I-names below denote provided interface balls; dependent components require those same contracts."),
    table(["Browser / entry point", "Service composition", "Data boundary"], [
        ["Nginx serves HTML/CSS/JS and routes /api/*", "Auth (IAuth) → Bank (IQuestions) → Exam (IExams)", "Each stateful service has its own SQLite volume"],
        ["Instructor/student interactions", "Exam → Grading (IGrade) → Bank (IQuestions)", "Answer keys remain in Bank"],
        ["Results displayed in UI", "Exam → Notifications (INotify) and Reports (IReports)", "Result and message stores are separate"]], [54*mm,65*mm,47*mm]),
    P("Composition and integration", "SubP12"),
    P("The web layer composes components hierarchically through Nginx. Starting, saving and submitting an exam follow a sequential workflow. The exam service mediates result creation and fans out to report and notification components. HTTP and OpenAPI form a direct synchronous integration pattern; service databases are not shared."),
    P("Interface invariants", "SubP12"),
    bullets(["Instructors can publish only their own active questions. Publication locks the prompt and answer key. Archiving preserves existing exams and excludes the question from new ones.",
             "An attempt belongs to one student and one exam; the database enforces uniqueness.",
             "The server sets the attempt deadline to the earlier of exam close and allowed duration.",
             "After submission, saved answers cannot be changed; the grade is computed from server-side keys.",
             "Students receive their own result and notification; instructors see only their own exams' results."]),
    P("The four additional business, interaction, data-flow and CI workflows are in <font face='Courier'>docs/workflows.md</font>.")
])

page(title(5,"API contracts and data design") + [
    P("FastAPI exports OpenAPI 3 contracts for each service. Request and response models specify types, bounds and HTTP status codes; the checked-in JSON files are generated by <font face='Courier'>contracts/generate.py</font>. This allows separate component teams to inspect the contract before changing an endpoint."),
    table(["Store", "Main tables", "Important constraints"], [
        ["Auth", "users, login_attempts", "Unique normalized email, salted password hash and a five-minute sign-in window"],
        ["Bank", "questions", "Owner, correct option, archive flag and publication lock"],
        ["Exam", "exams, attempts", "Unique exam/student attempt, UTC deadline, saved answer JSON"],
        ["Notifications", "notices", "User ID, created time and read flag"],
        ["Reports", "results, question_results", "One result per attempt, question outcome per row"]], [29*mm,40*mm,97*mm]),
    P("Internal event-like calls", "SubP12"),
    P("On submission, Exam calls Grading, then sends the final result to Reports and a result notice to Notifications. Calls are synchronous REST rather than a queue, appropriate for a small demo. Reporting inserts use <font face='Courier'>INSERT OR IGNORE</font> for retry tolerance. A future version should use a durable outbox to guarantee notifications when a downstream service fails."),
    P("Question difficulty", "SubP12"),
    P("For question <font face='Courier'>q</font>, success rate = 100 × number of correct submitted responses / number of submitted responses that included <font face='Courier'>q</font>. A lower rate suggests a harder question, but instructors should review sample size and ambiguity before changing an item."),
    P("API discoverability", "SubP12"),
    P("The public browser routes are under <font face='Courier'>/api/auth/</font>, <font face='Courier'>/api/bank/</font>, <font face='Courier'>/api/exam/</font>, <font face='Courier'>/api/reports/</font> and <font face='Courier'>/api/notifications/</font>. The grading route is not exposed by Nginx.")
])

page(title(6,"Common features, packaging and deployment") + [
    P("Authentication verifies signed tokens and enforces a five-minute limit of five failed sign-ins per email address. A successful sign-in clears the count. Services preserve the session during temporary authentication outages and reject invalid tokens. Passwords use salted PBKDF2 hashes, and tokens expire after eight hours."),
    P("Notifications", "SubP12"),
    P("The in-app notification component receives a result event from Exam, stores an exam score message and exposes a user-scoped list. This component can be reused for reminders or announcements later."),
    P("Report management", "SubP12"),
    P("Reports stores question outcomes and computes average scores and pass rates. The dashboard and PDF use the same exam and UTC date filters. When a user changes the filters quickly, only the latest response can update the table or enable export."),
    P("Payment", "SubP12"),
    P("P12 marks exam fees as optional. This project has no fee feature, so a payment integration is not applicable. No real or sandbox money is involved."),
    P("Containers", "SubP12"),
    P("Each of six services builds its own image using the common Dockerfile with a service build argument. Compose starts them with separate environment variables and volumes; Nginx serves the web UI. The same shared helper code is copied into each image, but service data remains independent. The command <font face='Courier'>docker compose up --build -d</font> starts the system on port 8080."),
    P("Security and production limits", "SubP12"),
    P("This is a classroom prototype. Before public deployment, add HTTPS, secret management, password reset, audit logs, stronger account verification and a durable event outbox. The provided environment example explicitly asks the team to replace demo secrets.")
])

page(title(7,"Verification and test evidence") + [
    P("All 35 Python tests and four JavaScript tests passed on 22 December. The integration suite exercises the six FastAPI services in process. A separate Docker run verified HTTP routing through Nginx."),
    table(["Check", "Evidence / expected result"], [
        ["Authentication", "Parallel sign-ins respect the limit. A temporary service failure preserves the session, while an invalid token ends it."],
        ["Grading unit", "One correct and one missing answer gives 1/2 and 50%"],
        ["Question history", "Published questions reject edits. Archived items remain usable in existing attempts but cannot enter new exams."],
        ["Exam unit", "Naive schedule times and out-of-range answers rejected"],
        ["Notifications unit", "Repeated result event creates one in-app notice"],
        ["Report filters", "Reversed response order preserves the latest selection, UTC dates and matching PDF."],
        ["Role boundary", "Student question creation returns 403"],
        ["Exam integration", "Instructor creates question/exam; student starts, saves and submits"],
        ["Answer-key safety", "Student attempt representation excludes correct_index"],
        ["Final state", "Resaving after submission returns 409"],
        ["Outputs", "The one-question test produced a 100% pass rate, one notification and a valid PDF."]], [43*mm,123*mm]),
    P("Continuous integration", "SubP12"),
    P('The <link href="https://github.com/Manuel-heav/p12-online-exam-auto-grading/actions/runs/51041870540" color="#304BC9">GitHub Actions run on merged commit 80013e1</link> passed the Python and JavaScript checks, validated Compose and built the Exam image.'),
    P("Browser verification", "SubP12"),
    P("In Chrome, an instructor edited a question and published an exam. A student saved an answer, reloaded, resumed, scored 1/1 and marked the notice as read. The instructor exported the matching result. The separate four-question demo in docs/demo/ has one pass and one fail.")
])

page(title(8,"Synthetic data analysis and outputs") + [
    P("The Python tool output uses a fixed NumPy random seed to generate 100 synthetic attempts across five exams, 20 attempts per exam and ten question outcomes per attempt. pandas groups results by exam, question and day, and writes CSV and Excel files. The notebook repeats the workflow in Google Colab without requiring real records."),
    table(["Demo metric", "Value", "Meaning"], [
        ["Attempts", "100", "Generated only; not real submissions"],
        ["Overall mean score", "68.4%", "Arithmetic mean of synthetic attempt percentages"],
        ["Overall pass rate", "89.0%", "Synthetic attempts with at least 5/10 correct"],
        ["Lowest mean exam", "Interfaces", "Lowest among the five generated exam means"]], [50*mm,33*mm,83*mm]),
    P("The generated files include <font face='Courier'>synthetic_results.csv</font>, <font face='Courier'>synthetic_question_outcomes.csv</font>, <font face='Courier'>scores_by_exam.csv</font>, <font face='Courier'>difficulty_by_question.csv</font>, <font face='Courier'>submissions_by_day.csv</font>, <font face='Courier'>score_distribution.csv</font> and <font face='Courier'>analysis_dashboard.xlsx</font>. The four score bands match the live instructor report. They provide inspectable tool evidence in the repository."),
    P("Interpretation limits", "SubP12"),
    P("These numbers demonstrate calculations only. They cannot be used to infer student ability, exam quality or real pass rates. A question success rate based on 20 responses is especially sensitive to chance and needs instructor review."),
    P("Connection to the live system", "SubP12"),
    P("The application report computes analogous metrics from stored exam submissions. The synthetic notebook is kept separate to avoid mixing demonstration data with actual users. It also permits a presentation even before students have submitted a demo exam.")
])

page(title(9,"Team contributions and references") + [
    P("The five members merged six pull requests into main on 22 December 2026. Each row links to the changes and lists selected commits."),
    table(["Member", "Contribution", "Pull request", "Commits"], [
        ["Beimnet Tadesse", "Registration, roles and sign-in protection", '<link href="https://github.com/Manuel-heav/p12-online-exam-auto-grading/pull/7" color="#304BC9">#7</link>, <link href="https://github.com/Manuel-heav/p12-online-exam-auto-grading/pull/11" color="#304BC9">#11</link>', "ac1a13c, 1c745e3"],
        ["Amanuel Melkamu", "Question editing, filtering and archiving", '<link href="https://github.com/Manuel-heav/p12-online-exam-auto-grading/pull/9" color="#304BC9">#9</link>', "8c5e1b9, 2fefcfe"],
        ["Alazar Zemene", "Attempt expiry, resume and autosave", '<link href="https://github.com/Manuel-heav/p12-online-exam-auto-grading/pull/8" color="#304BC9">#8</link>', "96433e8, ad52232"],
        ["Alan Sultan", "Answer validation and notification controls", '<link href="https://github.com/Manuel-heav/p12-online-exam-auto-grading/pull/10" color="#304BC9">#10</link>', "0736162, d07d042"],
        ["Amanuael Kebede", "Reports, PDF export and Python analysis", '<link href="https://github.com/Manuel-heav/p12-online-exam-auto-grading/pull/6" color="#304BC9">#6</link>', "419c884, feec76a, d218f33"]], [38*mm,68*mm,25*mm,35*mm]),
    P("Integration and demo", "SubP12"),
    P("Amanuael Kebede integrated the shared UI and tests, fixed the report filter race and protected published questions. The contribution record links each issue and pull request. The 15-minute demo follows docs/demo-checklist.md."),
    P("References and reuse citations", "SubP12"),
    P("The SWEG5107 Group Project Assignment (pages 1-3 and 11-13) set a deadline of 18 December 2026. The group verified the integrated project on 22 December 2026.", "SmallP12"),
    P("FastAPI: https://fastapi.tiangolo.com/features/ | Python sqlite3: https://docs.python.org/3/library/sqlite3.html | Docker Compose: https://docs.docker.com/compose/", "SmallP12"),
    P("GitHub Actions: https://docs.github.com/en/actions | Nginx: https://nginx.org/en/docs/ | ReportLab: https://docs.reportlab.com/", "SmallP12"),
    P("pandas: https://pandas.pydata.org/docs/ | NumPy: https://numpy.org/doc/", "SmallP12"),
    P('<link href="https://openai.com/codex/" color="#304BC9">OpenAI Codex</link> assisted with implementation, integration, tests and documentation. <link href="https://claude.ai/" color="#304BC9">Claude</link> assisted with the authentication changes and tests in pull request #11.', "SmallP12")
])

def footer(canvas, doc):
    canvas.saveState()
    width, height = A4
    canvas.setStrokeColor(colors.HexColor("#DDE3F1"))
    canvas.line(22*mm, 18*mm, width-22*mm, 18*mm)
    canvas.setFont("Helvetica", 8)
    canvas.setFillColor(MUTED)
    canvas.drawString(22*mm, 13*mm, "P12  /  Online Exam and Auto-Grading")
    canvas.drawRightString(width-22*mm, 13*mm, str(doc.page))
    canvas.restoreState()

doc = SimpleDocTemplate(str(ROOT/"project-report.pdf"), pagesize=A4, rightMargin=22*mm,
                        leftMargin=22*mm, topMargin=22*mm, bottomMargin=23*mm,
                        title="P12 Online Exam and Auto-Grading - Project Report")
doc.build(story, onFirstPage=cover, onLaterPages=footer)
print(ROOT/"project-report.pdf")
