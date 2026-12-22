# Python data analysis tool output

Run `python3 analysis/analyze.py` from the repository root. It creates deterministic **synthetic** exam results, cleans dates, aggregates scores and pass rates with pandas and NumPy, and exports CSV and Excel sheets in `artifacts/`. `score_distribution.csv` includes four score bands for each exam and all exams, matching the live report's band boundaries. No student records are used.

`online_exam_analysis.ipynb` is the same workflow formatted for Google Colab. The [executed shared copy](https://colab.research.google.com/drive/1U27leDA53GC-xKcIcUxf5Wc0vemUztga) contains the 100-attempt synthetic run and score-band output. The repo output remains reproducible without a Google account. The final report labels all statistics as synthetic demo data.
