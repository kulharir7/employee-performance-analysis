"""Employee Performance Analysis — end-to-end pipeline.

Steps:
  1. Load raw HR data (data/employee_dataset_raw.csv)
  2. Clean: dedupe, normalise categories, handle missing values,
     derive Attrition from the 31-12-9999 sentinel date
  3. Explore: aggregates that answer "what drives performance?"
  4. Export: cleaned CSV, static report figures (PNG),
     reports/insights.md, and docs/data.js for the live dashboard

Run from the repo root:  python src/analysis.py
"""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "employee_dataset_raw.csv"
CLEAN = ROOT / "data" / "employee_dataset_clean.csv"
FIGURES = ROOT / "reports" / "figures"
INSIGHTS = ROOT / "reports" / "insights.md"
DATA_JS = ROOT / "docs" / "data.js"

# Reference palette (validated categorical order, light-surface steps)
BLUE, ORANGE, AQUA = "#2a78d6", "#eb6834", "#1baf7a"
INK, MUTED, GRID, SURFACE = "#0b0b0b", "#898781", "#e1e0d9", "#fcfcfb"

ACTIVE_SENTINEL = "31-12-9999"


# ---------------------------------------------------------------- cleaning
def load_and_clean() -> tuple[pd.DataFrame, dict]:
    raw = pd.read_csv(RAW)
    log: dict = {"raw_rows": len(raw)}

    df = raw.drop_duplicates().copy()
    log["duplicates_removed"] = log["raw_rows"] - len(df)

    # "Development" and "Software Development" are the same team
    df["Department"] = df["Department"].replace({"Development": "Software Development"})

    log["missing_filled"] = int(df[["Gender", "Marital Status"]].isna().sum().sum())
    df[["Gender", "Marital Status"]] = df[["Gender", "Marital Status"]].fillna("Unknown")

    # 31-12-9999 is an "still employed" sentinel, everything else is an exit date
    df["Attrition"] = (df["Last Working Day"] != ACTIVE_SENTINEL).map({True: "Left", False: "Active"})

    df["Experience Band"] = pd.cut(
        df["Years of Experience"],
        bins=[-1, 1, 4, 100],
        labels=["0-1 yrs", "2-4 yrs", "5+ yrs"],
    )

    log["clean_rows"] = len(df)
    df.to_csv(CLEAN, index=False)
    return df, log


# ---------------------------------------------------------------- analysis
def analyse(df: pd.DataFrame) -> dict:
    hike_by_rating = df.groupby("Performance Rating")["Percent Salary Hike"].mean().round(1)
    by_dept = (
        df.groupby("Department")
        .agg(
            employees=("Employee Name", "count"),
            avg_rating=("Performance Rating", "mean"),
            avg_income=("Monthly Income", "mean"),
            avg_hike=("Percent Salary Hike", "mean"),
        )
        .round(1)
        .sort_values("employees", ascending=False)
    )
    corr = (
        df[["Age", "Monthly Income", "Years of Experience", "Percent Salary Hike", "Performance Rating"]]
        .corr()
        .round(2)
    )
    return {
        "hike_by_rating": hike_by_rating,
        "by_dept": by_dept,
        "rating_counts": df["Performance Rating"].value_counts().sort_index(),
        "attrition_rate": round((df["Attrition"] == "Left").mean() * 100, 1),
        "corr": corr,
        "income_by_rating": df.groupby("Performance Rating")["Monthly Income"].median().round(0),
    }


# ---------------------------------------------------------------- figures
def _style_axes(ax):
    ax.set_facecolor(SURFACE)
    for spine in ("top", "right", "left"):
        ax.spines[spine].set_visible(False)
    ax.spines["bottom"].set_color(GRID)
    ax.tick_params(colors=MUTED, labelsize=9)
    ax.yaxis.grid(True, color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)


def make_figures(df: pd.DataFrame, results: dict) -> None:
    FIGURES.mkdir(parents=True, exist_ok=True)
    plt.rcParams.update({"font.family": "DejaVu Sans", "text.color": INK, "figure.facecolor": SURFACE})

    # 1. Salary hike vs performance rating — the headline finding
    fig, ax = plt.subplots(figsize=(6, 4))
    hbr = results["hike_by_rating"]
    ax.bar(hbr.index.astype(str), hbr.values, color=[BLUE, ORANGE], width=0.45)
    for i, v in enumerate(hbr.values):
        ax.text(i, v + 0.3, f"{v}%", ha="center", fontsize=10, color=INK)
    ax.set_title("Average salary hike by performance rating", fontsize=11, color=INK, pad=12)
    ax.set_xlabel("Performance rating", color=MUTED)
    _style_axes(ax)
    fig.tight_layout()
    fig.savefig(FIGURES / "hike_by_rating.png", dpi=150)
    plt.close(fig)

    # 2. Headcount by department
    fig, ax = plt.subplots(figsize=(7, 4))
    dept = results["by_dept"]["employees"]
    ax.barh(dept.index[::-1], dept.values[::-1], color=BLUE, height=0.55)
    ax.set_title("Employees by department", fontsize=11, color=INK, pad=12)
    _style_axes(ax)
    ax.xaxis.grid(True, color=GRID, linewidth=0.8)
    ax.yaxis.grid(False)
    fig.tight_layout()
    fig.savefig(FIGURES / "headcount_by_department.png", dpi=150)
    plt.close(fig)

    # 3. Income vs experience, split by rating group
    fig, ax = plt.subplots(figsize=(6.5, 4.5))
    for rating, colour in [(3, BLUE), (5, ORANGE)]:
        sub = df[df["Performance Rating"] == rating]
        ax.scatter(sub["Years of Experience"], sub["Monthly Income"],
                   s=70, color=colour, label=f"Rating {rating}", edgecolors=SURFACE, linewidths=2)
    ax.legend(frameon=False, labelcolor=INK)
    ax.set_title("Monthly income vs years of experience", fontsize=11, color=INK, pad=12)
    ax.set_xlabel("Years of experience", color=MUTED)
    ax.set_ylabel("Monthly income", color=MUTED)
    _style_axes(ax)
    fig.tight_layout()
    fig.savefig(FIGURES / "income_vs_experience.png", dpi=150)
    plt.close(fig)

    # 4. Correlation heatmap (sequential blues — magnitude reads light→dark)
    fig, ax = plt.subplots(figsize=(6.5, 5))
    corr = results["corr"]
    im = ax.imshow(corr.values, cmap="Blues", vmin=-1, vmax=1)
    ax.set_xticks(range(len(corr)), corr.columns, rotation=30, ha="right", fontsize=8, color=MUTED)
    ax.set_yticks(range(len(corr)), corr.columns, fontsize=8, color=MUTED)
    for i in range(len(corr)):
        for j in range(len(corr)):
            val = corr.values[i, j]
            ax.text(j, i, f"{val:.2f}", ha="center", va="center", fontsize=8,
                    color=SURFACE if val > 0.5 else INK)
    ax.set_title("Correlation matrix", fontsize=11, color=INK, pad=12)
    fig.colorbar(im, ax=ax, shrink=0.8)
    fig.tight_layout()
    fig.savefig(FIGURES / "correlation_matrix.png", dpi=150)
    plt.close(fig)


# ---------------------------------------------------------------- exports
def write_insights(results: dict, log: dict) -> None:
    hbr = results["hike_by_rating"]
    lines = [
        "# Key insights",
        "",
        f"- **Data quality:** {log['raw_rows']} raw rows -> {log['clean_rows']} after removing "
        f"{log['duplicates_removed']} duplicates; {log['missing_filled']} missing categorical values "
        "filled as 'Unknown'; 'Development' merged into 'Software Development'.",
        f"- **Pay-for-performance is real:** top raters (5) received an average hike of "
        f"{hbr.get(5, 0)}% vs {hbr.get(3, 0)}% for rating-3 employees — roughly "
        f"{round(hbr.get(5, 0) / max(hbr.get(3, 1), 1), 1)}x higher.",
        f"- **Ratings are compressed:** only ratings {list(results['rating_counts'].index)} appear — "
        "a classic central-tendency pattern in HR review data.",
        f"- **Income does not track ratings:** median income for rating-5 employees is "
        f"{int(results['income_by_rating'].get(5, 0))} vs {int(results['income_by_rating'].get(3, 0))} "
        "for rating-3 — rewards flow through hikes, not base pay.",
        f"- **Attrition:** {results['attrition_rate']}% of unique employees have left.",
        "",
        "## Department summary",
        "",
        results["by_dept"].to_markdown(),
    ]
    INSIGHTS.write_text("\n".join(lines), encoding="utf-8")


def export_dashboard_data(df: pd.DataFrame, results: dict, log: dict) -> None:
    payload = {
        "meta": {
            "generatedAt": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
            "source": "data/employee_dataset_raw.csv",
            "rawRows": log["raw_rows"],
            "cleanRows": log["clean_rows"],
            "duplicatesRemoved": log["duplicates_removed"],
            "missingFilled": log["missing_filled"],
        },
        "records": df.rename(
            columns={
                "Employee Name": "name", "Age": "age", "Department": "dept",
                "Education": "education", "Gender": "gender", "Marital Status": "marital",
                "Monthly Income": "income", "Years of Experience": "experience",
                "Percent Salary Hike": "hike", "Performance Rating": "rating",
                "Attrition": "attrition", "Experience Band": "expBand",
            }
        )[["name", "age", "dept", "education", "gender", "marital",
           "income", "experience", "hike", "rating", "attrition", "expBand"]]
        .astype({"expBand": str})
        .to_dict(orient="records"),
    }
    DATA_JS.write_text("window.EMP_DATA = " + json.dumps(payload, indent=1) + ";\n", encoding="utf-8")


def main() -> None:
    df, log = load_and_clean()
    results = analyse(df)
    make_figures(df, results)
    write_insights(results, log)
    export_dashboard_data(df, results, log)

    print(f"Cleaned {log['raw_rows']} -> {log['clean_rows']} rows "
          f"({log['duplicates_removed']} duplicates, {log['missing_filled']} missing values filled)")
    print(f"Attrition rate: {results['attrition_rate']}%")
    print("Hike by rating:", dict(results["hike_by_rating"]))
    print(f"Outputs: {CLEAN.name}, {len(list(FIGURES.glob('*.png')))} figures, insights.md, docs/data.js")


if __name__ == "__main__":
    main()
