# Python data analysis tool output

Run `python3 analysis/analyze.py` from the repository root. It creates deterministic **synthetic** exam results, cleans dates, aggregates scores and pass rates with pandas and NumPy, and exports CSV and Excel sheets in `artifacts/`. `score_distribution.csv` includes four score bands for each exam and all exams, matching the live report's band boundaries. No student records are used.

`online_exam_analysis.ipynb` is the same workflow formatted for Google Colab. Upload it to Colab, run all cells, and share the notebook link with the group. The repo output remains reproducible without a Google account. The final report labels all statistics as synthetic demo data.
