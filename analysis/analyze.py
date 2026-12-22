"""Reproducible synthetic results analysis; safe to run in Google Colab."""
from pathlib import Path

import numpy as np
import pandas as pd


def analyze(output_dir=Path("artifacts")):
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(12)
    exams = ["Components", "Interfaces", "Composition", "Reuse", "Integration"]
    base = pd.Timestamp("2026-12-01", tz="UTC")
    rows = []
    detail = []
    attempt_id = 1
    for exam_id, exam in enumerate(exams, 1):
        for student_id in range(1, 21):
            day = int(rng.integers(0, 10))
            abilities = [.78, .68, .61, .72, .65]
            probabilities = np.clip(rng.normal(abilities[exam_id-1], .14, 10), .10, .98)
            answers = rng.random(10) < probabilities
            score = int(answers.sum())
            rows.append({"attempt_id": attempt_id, "exam_id": exam_id, "exam": exam,
                         "student_id": student_id, "submitted_at": (base+pd.Timedelta(days=day)).isoformat(),
                         "score": score, "total": 10, "percent": score*10, "passed": score >= 5})
            for question_id, correct in enumerate(answers, 1):
                detail.append({"attempt_id": attempt_id, "exam": exam,
                               "question_id": question_id, "correct": int(correct)})
            attempt_id += 1
    results = pd.DataFrame(rows)
    questions = pd.DataFrame(detail)
    by_exam = results.groupby("exam", as_index=False).agg(attempts=("score", "size"), average_percent=("percent", "mean"), pass_rate=("passed", "mean"))
    by_exam["pass_rate"] = (by_exam["pass_rate"]*100).round(1)
    by_question = questions.groupby(["exam", "question_id"], as_index=False).agg(attempts=("correct", "size"), success_rate=("correct", "mean"))
    by_question["success_rate"] = (by_question["success_rate"]*100).round(1)
    results["day"] = pd.to_datetime(results["submitted_at"], utc=True).dt.date.astype(str)
    by_day = results.groupby("day", as_index=False).agg(submissions=("attempt_id", "size"), mean_score=("percent", "mean"))
    # Match the score bands shown in the live instructor report.
    labels = ["0-39%", "40-59%", "60-79%", "80-100%"]
    results["score_band"] = pd.cut(results["percent"], bins=[-1, 39, 59, 79, 100], labels=labels)
    distribution_rows = []
    for exam, group in [("All exams", results), *results.groupby("exam", sort=True)]:
        counts = group["score_band"].value_counts(sort=False)
        for label in labels:
            count = int(counts[label])
            distribution_rows.append({"exam": exam, "score_band": label, "attempts": count,
                                      "share_percent": round(100 * count / len(group), 1)})
    distribution = pd.DataFrame(distribution_rows)
    for name, frame in (("synthetic_results", results), ("synthetic_question_outcomes", questions),
                        ("scores_by_exam", by_exam), ("difficulty_by_question", by_question),
                        ("submissions_by_day", by_day), ("score_distribution", distribution)):
        frame.to_csv(output_dir/f"{name}.csv", index=False)
    with pd.ExcelWriter(output_dir/"analysis_dashboard.xlsx", engine="openpyxl") as writer:
        by_exam.to_excel(writer, sheet_name="Scores by exam", index=False)
        by_question.to_excel(writer, sheet_name="Question difficulty", index=False)
        by_day.to_excel(writer, sheet_name="Submissions by day", index=False)
        distribution.to_excel(writer, sheet_name="Score distribution", index=False)
        results.to_excel(writer, sheet_name="Synthetic data", index=False)
    return {"attempts": len(results), "exams": len(exams), "overall_average": round(float(results["percent"].mean()), 1),
            "overall_pass_rate": round(float(results["passed"].mean()*100), 1),
            "hardest_exam": by_exam.loc[by_exam["average_percent"].idxmin(), "exam"]}


if __name__ == "__main__":
    print(analyze())
