# Employee Performance Analysis

End-to-end data science project on an HR employee dataset — data cleaning, exploratory
analysis, statistical insights, and a **live interactive dashboard** hosted on GitHub Pages.

**Live dashboard →** https://kulharir7.github.io/employee-performance-analysis/

## Project structure

```
├── data/
│   ├── employee_dataset_raw.csv     # original dataset (25 rows, 11 columns)
│   └── employee_dataset_clean.csv   # cleaned output (generated)
├── src/
│   └── analysis.py                  # full pipeline: clean → analyse → export
├── reports/
│   ├── figures/                     # static PNG charts (generated)
│   └── insights.md                  # key findings (generated)
├── docs/                            # GitHub Pages site
│   ├── index.html                   # interactive dashboard (Chart.js)
│   └── data.js                      # dashboard data feed (generated)
└── requirements.txt
```

## Data cleaning

The raw dataset ships with realistic quality problems, all handled in `src/analysis.py`:

| Issue | Fix |
|---|---|
| 2 duplicate rows ("Adam" ×3) | `drop_duplicates()` |
| Missing Gender / Marital Status (3 cells) | filled as `Unknown` |
| `Development` vs `Software Development` | merged into one department |
| `31-12-9999` sentinel in Last Working Day | decoded into an **Attrition** flag (Active / Left) |

## Key findings

- **Pay-for-performance is real** — rating-5 employees averaged a **21.8% salary hike**
  vs **13.0%** for rating-3 (≈1.7× higher). Salary hike is the strongest correlate of
  performance rating in the dataset.
- **Ratings are compressed** — only ratings 3 and 5 appear, a classic central-tendency
  bias in HR review data.
- **Base pay does not track ratings** — median monthly income is similar across rating
  groups; rewards flow through hikes, not salary level.
- **Attrition is 8.7%** — 2 of 23 unique employees have exit dates.

Full numbers in [reports/insights.md](reports/insights.md).

## Dashboard

The dashboard in `docs/` is a single-page app (vanilla JS + Chart.js) with:

- KPI tiles — headcount, avg rating, avg income, avg hike, attrition
- 6 interactive charts with hover tooltips
- **Live filters** — department, rating, and name search re-render every chart,
  KPI and the data table instantly
- Light/dark theme (follows the OS, manual toggle included)
- Cleaned records table as an accessible fallback view

## Run it yourself

```bash
pip install -r requirements.txt
python src/analysis.py        # regenerates clean CSV, figures, insights, docs/data.js
```

Then open `docs/index.html` in a browser.

## Author

[kulharir7](https://github.com/kulharir7)
