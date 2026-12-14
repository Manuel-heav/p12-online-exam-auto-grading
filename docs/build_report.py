"""Generate the concise 10-page assignment report from editable source."""
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak, ListFlowable, ListItem

ROOT = Path(__file__).parent
BLUE = colors.HexColor("#304BC9")
INK = colors.HexColor("#1C2942")
MUTED = colors.HexColor("#59677E")
PALE = colors.HexColor("#EFF2FD")
styles = getSampleStyleSheet()
styles.add(ParagraphStyle(name="CoverTitleP12", parent=styles["Title"], fontName="Helvetica-Bold", fontSize=29, leading=33, textColor=INK, spaceAfter=16))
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

page([
    Spacer(1,42*mm), P("ADDIS ABABA SCIENCE AND TECHNOLOGY UNIVERSITY", "KickerP12"),
    P("Online Exam and<br/>Auto-Grading System", "CoverTitleP12"),
    P("P12 / Software Component Design (SWEG5107)", "SubP12"),
    Spacer(1,10*mm),
    P("A six-component classroom system for creating objective questions, scheduling timed exams, autosaving student answers, grading submissions, sending result notifications, and analyzing performance."),
    Spacer(1,10*mm),
    table(["Project brief", "Submission"], [["Team size: five students", "18 December 2026"], ["Version", "1.1 team review"], ["Data", "Synthetic and anonymised only"]], [83*mm,83*mm]),
    Spacer(1,11*mm),
    P("Team: Bemnet; Amanuel Melkamu; Alazar Zemene; Alan Sultan; Amanuael Kebede. Repository: github.com/Manuel-heav/p12-online-exam-auto-grading. The shared Colab link should be added after the notebook is run.", "CaptionP12"),
    P("AI assistance disclosure: OpenAI Codex helped draft code, tests, diagrams and this report. Each member must review, revise and explain their owned work, as required by the assignment.", "CaptionP12")
])

page(title(1,"Project scope and user flows") + [
    P("The system supports two roles: instructors and students. An instructor builds a reusable question bank, publishes an exam with a start/end window, duration and pass threshold, then reviews scores and question difficulty. A student self-registers, starts an open exam, selects options, resumes an existing attempt, submits and sees the grade."),
    P("Four required features", "SubP12"),
    bullets(["Question bank and exam creation: multiple-choice questions with topic and correct option; instructor ownership is checked before an exam is published.",
             "Timed exam with autosave: start and deadline are stored on the server; answers are saved to the exam service as choices change.",
             "Automatic grading and notifications: the grading service fetches answer keys internally, scores the saved choices and triggers an in-app message.",
             "Results and question-analysis report: role-scoped results, mean score, pass rate, per-question success rate and PDF export."]),
    P("Out of scope for this small technical project", "SubP12"),
    P("Essay marking, payment, proctoring, large-scale concurrency, e-mail/SMS, question randomisation and production identity verification are excluded. Payment is optional for P12, so no payment adapter is required."),
    P("Acceptance journey", "SubP12"),
    P("Instructor login → create question → schedule exam → student registration and login → start attempt → save answers → submit → view result message → instructor report and PDF export."),
    P("Data policy", "SubP12"),
    P("The application demo and analysis use synthetic names and scores only. No real student records, exam results or money are required.")
])

page(title(2,"Tool plan and reuse") + [
    P("Two course tool areas were selected: GitHub and Python analysis in Colab. GitHub records individual feature branches, pull requests, reviews, meaningful commits and Actions CI. Python with pandas and NumPy provides a reproducible, synthetic question and score analysis. The notebook is self-contained and can run in Google Colab; the group must upload/share its Colab link."),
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
        ["Question Bank", "POST/GET /questions, POST /internal/questions", "Authentication /verify; Bank store"],
        ["Exam Scheduler & Attempts", "POST/GET /exams; start, save, submit, resume attempt", "Auth, Bank, Grading, Reports, Notifications; Exam store"],
        ["Auto-Grading", "POST /internal/grade", "Question Bank answer keys"],
        ["Notifications", "POST /internal/notify, GET /notifications", "Authentication /verify; Notice store"],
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
    bullets(["An instructor can include only their own existing questions in an exam.",
             "An attempt belongs to one student and one exam; the database enforces uniqueness.",
             "The server sets the attempt deadline to the earlier of exam close and allowed duration.",
             "After submission, saved answers cannot be changed; the grade is computed from server-side keys.",
             "Students receive their own result and notification; instructors see only their own exams' results."]),
    P("The four additional business, interaction, data-flow and CI workflows are in <font face='Courier'>docs/workflows.md</font>.")
])

page(title(5,"API contracts and data design") + [
    P("FastAPI exports OpenAPI 3 contracts for each service. Request and response models specify types, bounds and HTTP status codes; the checked-in JSON files are generated by <font face='Courier'>contracts/generate.py</font>. This allows separate component teams to inspect the contract before changing an endpoint."),
    table(["Store", "Main tables", "Important constraints"], [
        ["Auth", "users", "Unique lowercased e-mail; salted PBKDF2 hash; role check"],
        ["Bank", "questions", "Owner ID and valid correct option"],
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
    P("Authentication and roles are a separate service. The shared dependency asks it to verify bearer tokens, and endpoints enforce instructor or student privileges. Passwords use PBKDF2 with a per-user random salt. Tokens are signed with HMAC and expire after eight hours. Demo credentials are configuration, not hard-coded in the service logic."),
    P("Notifications", "SubP12"),
    P("The in-app notification component receives a result event from Exam, stores an exam score message and exposes a user-scoped list. This component can be reused for reminders or announcements later."),
    P("Report management", "SubP12"),
    P("The report component accepts result events, stores normalized question outcomes, filters results by optional exam ID, computes average score and pass rate, and exports a role-scoped PDF. It does not need direct access to the exam database."),
    P("Payment", "SubP12"),
    P("P12 marks exam fees as optional. This project has no fee feature, so a payment integration is not applicable. No real or sandbox money is involved."),
    P("Containers", "SubP12"),
    P("Each of six services builds its own image using the common Dockerfile with a service build argument. Compose starts them with separate environment variables and volumes; Nginx serves the web UI. The same shared helper code is copied into each image, but service data remains independent. The command <font face='Courier'>docker compose up --build -d</font> starts the system on port 8080."),
    P("Security and production limits", "SubP12"),
    P("This is a classroom prototype. Before public deployment, add HTTPS, secret management, rate limiting, password reset, audit logs, stronger account verification and a durable event outbox. The provided environment example explicitly asks the team to replace demo secrets.")
])

page(title(7,"Verification and test evidence") + [
    P("The repository includes unit and integration tests. At report generation, the local test command <font face='Courier'>PYTHONPATH=. python3 -m pytest -q</font> passed 7 tests. The integrated test starts all six FastAPI applications in-process and exercises their real routes with a local transport adapter."),
    table(["Check", "Evidence / expected result"], [
        ["Authentication unit", "Duplicate registration rejected, wrong password rejected, tampered token rejected"],
        ["Grading unit", "One correct and one missing answer gives 1/2 and 50%"],
        ["Bank unit", "Invalid correct option rejected; instructor ownership scopes listing"],
        ["Exam unit", "Naive schedule times and out-of-range answers rejected"],
        ["Notifications unit", "Repeated result event creates one in-app notice"],
        ["Reports unit", "Student/instructor result scope and question success rate verified"],
        ["Role boundary", "Student question creation returns 403"],
        ["Exam integration", "Instructor creates question/exam; student starts, saves and submits"],
        ["Answer-key safety", "Student attempt representation excludes correct_index"],
        ["Final state", "Resaving after submission returns 409"],
        ["Outputs", "Report pass rate is 100% for test attempt, notification exists, PDF begins with %PDF"]], [43*mm,123*mm]),
    P("Continuous integration", "SubP12"),
    P("GitHub Actions runs dependency installation, pytest, Compose validation and an exam-image Docker build on pushes and pull requests. Workflow run 49343748303 passed for commit 9bbe3a8. The team should also capture the final successful run after its member pull requests merge."),
    P("Manual demo test", "SubP12"),
    P("The presenter should create a synthetic question, publish an exam, register a student, answer, refresh/resume, submit and inspect notifications and report export. The fifteen-minute sequence is in <font face='Courier'>docs/demo-checklist.md</font>.")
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

page(title(9,"Team ownership, schedule and references") + [
    P("Bemnet owns authentication and role tests. Amanuel Melkamu owns question bank editing and filtering. Alazar Zemene owns exam scheduling, autosave and deadlines. Alan Sultan owns grading and notification controls. Amanuael Kebede owns reports, PDF export and Python analysis. Each member owns a reviewable pull request and presentation segment."),
    P("A transparent bootstrap commit may identify this AI-assisted draft. It does not count as a student's contribution. Every later commit must reflect actual member review and changes from their own account. Exact branch, commit and PR guidance is in <font face='Courier'>docs/contributions.md</font>."),
    P("Remaining team actions before submission", "SubP12"),
    bullets(["Add final pull request links, GitHub Actions evidence and the shared Colab link.",
             "Have each member revise, test and commit their component; obtain peer review on pull requests.",
             "Capture one real GitHub Actions run and rehearse the 15-minute live demo."]),
    P("References and reuse citations", "SubP12"),
    P("Assignment brief: supplied SWEG5107 Group Project Assignment PDF, pages 1-3 and 11-13.", "SmallP12"),
    P("FastAPI: https://fastapi.tiangolo.com/features/ | Python sqlite3: https://docs.python.org/3/library/sqlite3.html | Docker Compose: https://docs.docker.com/compose/", "SmallP12"),
    P("GitHub Actions: https://docs.github.com/en/actions | Nginx: https://nginx.org/en/docs/ | ReportLab: https://docs.reportlab.com/", "SmallP12"),
    P("pandas: https://pandas.pydata.org/docs/ | NumPy: https://numpy.org/doc/ | OpenAI Codex: https://openai.com/codex/", "SmallP12"),
    P("AI disclosure: OpenAI Codex was used to draft the initial implementation, tests, diagrams, documentation and presentation. The group must understand and revise it before submitting.", "SmallP12")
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
doc.build(story, onFirstPage=footer, onLaterPages=footer)
print(ROOT/"project-report.pdf")
