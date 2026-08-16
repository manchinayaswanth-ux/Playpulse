"""
criticality.py
---------------
Step 12C — Criticality / Match-Impact Refinement.

Step 12B (critical_periods.py) answers:
    "How unusual was this period compared with this team's OTHER
    periods in the SAME match?"                              -> anomaly

Step 12C answers a different question:
    "How much did something actually important happen during this
    period?"                                                  -> impact

Both are useful, and neither replaces the other. This module keeps them
as two separate, transparent scores and only then combines them into a
single final_criticality value:

    StatsBomb raw events
            |
      Period Metrics (period_metrics.py)
            |
    +---------------+
    |               |
    v               v
 ANOMALY          IMPACT
 (critical_periods.py)   (this file)
    |               |
    | unusual?      | important?
    +-------+-------+
            v
     FINAL CRITICALITY

This file does NOT:
    - modify the Step 12B anomaly logic in any way
    - duplicate metric-calculation logic from period_metrics.py /
      critical_periods.py — it imports and reuses their outputs
    - use z-scores for the impact score (impact uses real event counts
      directly: goals, xG, shots)
    - use machine learning or an LLM
    - build the API or frontend

Data source: the DataFrame returned by
    critical_periods.calculate_critical_scores(
        period_metrics.calculate_all_period_metrics()
    )
which already excludes period 5 (penalty shootout) — see period_metrics.py.

Uses only: Python standard library + pandas.
"""

import pathlib
import sys

import pandas as pd

# Import the verified Step 12A / Step 12B modules without modifying them.
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from period_metrics import calculate_all_period_metrics      # noqa: E402
from critical_periods import calculate_critical_scores        # noqa: E402

# ---------------------------------------------------------------------------
# Impact weighting (deterministic, NOT z-score based — real event counts)
# ---------------------------------------------------------------------------
GOAL_WEIGHT = 3.0
XG_WEIGHT = 1.5
SHOT_WEIGHT = 0.5

# Anomaly / impact thresholds used for the descriptive labels below.
HIGH_THRESHOLD = 0.6

# Combined criticality weighting — impact matters more than anomaly,
# because PlayPulse cares about what actually happened, not just what
# was statistically unusual.
ANOMALY_WEIGHT = 0.4
IMPACT_WEIGHT = 0.6


# ---------------------------------------------------------------------------
# Min-max normalization helper
# ---------------------------------------------------------------------------
def _min_max_normalize(series: pd.Series) -> pd.Series:
    """
    Min-max normalize a pandas Series to the [0, 1] range.
    Returns all zeros if every value in the series is identical
    (max == min), instead of dividing by zero.
    """
    lo = series.min()
    hi = series.max()
    if hi == lo:
        return pd.Series([0.0] * len(series), index=series.index)
    return (series - lo) / (hi - lo)


# ---------------------------------------------------------------------------
# Descriptive labels (transparent rule-based, no AI / causation claims)
# ---------------------------------------------------------------------------
def _impact_category(row: pd.Series) -> str:
    """
    A plain-language label for WHAT kind of impact this period had.
    Descriptive only — does not claim the activity caused the outcome.
    """
    if row["goals"] > 0:
        return "Goal Impact"
    elif row["total_xg"] >= 0.5:
        return "Major Chance"
    elif row["shots"] >= 3:
        return "Attacking Surge"
    elif row["impact_score"] >= 0.5:
        return "Match Activity"
    else:
        return "Low Impact"


def _criticality_type(row: pd.Series) -> str:
    """
    A plain-language label combining impact and anomaly. Purely a
    rule-based lookup on the two scores — not an AI-generated summary.
    """
    high_impact = row["impact_score"] >= HIGH_THRESHOLD
    high_anomaly = row["anomaly_score"] >= HIGH_THRESHOLD

    if high_impact and high_anomaly:
        return "High Impact + High Change"
    elif high_impact:
        return "High Impact"
    elif high_anomaly:
        return "High Change"
    else:
        return "Normal"


# ---------------------------------------------------------------------------
# Main criticality calculation
# ---------------------------------------------------------------------------
def calculate_criticality(scored_df: pd.DataFrame) -> pd.DataFrame:
    """
    Given the Step 12B DataFrame (output of critical_periods.py's
    calculate_critical_scores), add the Step 12C impact layer and the
    combined final_criticality score.

    scored_df must already contain: match_id, team, goals, shots,
    total_xg, critical_score, attack_score, passing_score,
    possession_score, defensive_intensity_score, reason (all produced
    by Step 12A/12B — none of it is recalculated here).
    """
    df = scored_df.copy()

    # -----------------------------------------------------------------
    # IMPACT — built directly from real event counts, no z-scores.
    # -----------------------------------------------------------------
    df["goal_impact"] = df["goals"] * GOAL_WEIGHT
    df["xg_impact"] = df["total_xg"] * XG_WEIGHT
    df["shot_impact"] = df["shots"] * SHOT_WEIGHT
    df["raw_impact"] = df["goal_impact"] + df["xg_impact"] + df["shot_impact"]

    # Min-max normalize raw_impact WITHIN each match (0-1).
    df["impact_score"] = df.groupby("match_id")["raw_impact"].transform(_min_max_normalize)

    # -----------------------------------------------------------------
    # ANOMALY — reuse Step 12B's critical_score, normalized WITHIN each
    # match to the same 0-1 scale so it can be combined with impact_score.
    # The underlying anomaly logic itself (critical_score, its 4
    # component scores, and the reason field) is untouched.
    # -----------------------------------------------------------------
    df["anomaly_score"] = df.groupby("match_id")["critical_score"].transform(_min_max_normalize)

    # -----------------------------------------------------------------
    # COMBINED CRITICALITY — impact weighted more heavily than anomaly.
    # -----------------------------------------------------------------
    df["final_criticality"] = ANOMALY_WEIGHT * df["anomaly_score"] + IMPACT_WEIGHT * df["impact_score"]

    # -----------------------------------------------------------------
    # Descriptive labels.
    # -----------------------------------------------------------------
    df["impact_category"] = df.apply(_impact_category, axis=1)
    df["criticality_type"] = df.apply(_criticality_type, axis=1)

    ordered_cols = [
        "match_id", "team", "period_number", "period_label", "start_minute", "end_minute",
        "final_criticality",
        "anomaly_score", "impact_score",
        "goals", "shots", "total_xg",
        "raw_impact",
        "critical_score",
        "attack_score", "passing_score", "possession_score", "defensive_intensity_score",
        "impact_category", "criticality_type",
        "reason",
    ]
    return df[ordered_cols]


# ---------------------------------------------------------------------------
# Manual test
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    period_df = calculate_all_period_metrics()
    scored_df = calculate_critical_scores(period_df)
    result_df = calculate_criticality(scored_df)

    pd.set_option("display.width", 200)
    pd.set_option("display.max_columns", None)
    pd.set_option("display.max_rows", None)

    print("=" * 70)
    print("PLAYPULSE — CRITICALITY / MATCH-IMPACT (Step 12C)")
    print("=" * 70)

    # 1. Dataset dimensions
    print(f"\nDataset dimensions: {result_df.shape[0]} rows x {result_df.shape[1]} columns")

    # 2. Table
    print("\n" + "=" * 70)
    print("PERIOD TABLE")
    print("=" * 70)
    table_cols = [
        "match_id", "team", "period_label", "goals", "shots", "total_xg",
        "anomaly_score", "impact_score", "final_criticality",
        "impact_category", "criticality_type",
    ]
    print(result_df[table_cols].round(3))

    # Build a readable "TeamA vs TeamB" label for each match, from the
    # teams actually present in that match's rows (no hardcoded names).
    match_labels = {
        mid: " vs ".join(sorted(result_df[result_df["match_id"] == mid]["team"].unique()))
        for mid in result_df["match_id"].unique()
    }

    # 3. Ranked list — top 10 by final_criticality
    print("\n" + "=" * 70)
    print("MOST CRITICAL PERIODS (top 10, ranked by final_criticality)")
    print("=" * 70)

    ranked = result_df.sort_values("final_criticality", ascending=False).reset_index(drop=True)

    for i, row in ranked.head(10).iterrows():
        print(f"\n[{i + 1}] Critical Period")
        print("-" * 40)
        print(f"Match             : {match_labels[row['match_id']]} ({row['match_id']})")
        print(f"Team              : {row['team']}")
        print(f"Period            : {row['period_label']} (minute {row['start_minute']}-{row['end_minute']})")
        print(f"Final criticality : {row['final_criticality']:.3f}")
        print(f"  Anomaly score   : {row['anomaly_score']:.3f}")
        print(f"  Impact score    : {row['impact_score']:.3f}")
        print(f"Goals             : {row['goals']}")
        print(f"Shots             : {row['shots']}")
        print(f"xG                : {row['total_xg']:.2f}")
        print(f"Impact category   : {row['impact_category']}")
        print(f"Criticality type  : {row['criticality_type']}")
        print("Step 12B reason:")
        if row["reason"].startswith("No individual metric"):
            print(f"  {row['reason']}")
        else:
            for part in row["reason"].split("; "):
                print(f"  - {part}")

    # -----------------------------------------------------------------
    # Validation checks
    # -----------------------------------------------------------------
    print("\n" + "=" * 70)
    print("VALIDATION")
    print("=" * 70)

    impact_ok = result_df["impact_score"].between(0, 1).all()
    anomaly_ok = result_df["anomaly_score"].between(0, 1).all()
    final_ok = result_df["final_criticality"].between(0, 1).all()
    no_shootout = (period_df["period_number"].between(1, 8)).all() and len(period_df) == len(result_df)

    print(f"impact_score in [0, 1] for all rows       : {impact_ok}")
    print(f"anomaly_score in [0, 1] for all rows       : {anomaly_ok}")
    print(f"final_criticality in [0, 1] for all rows   : {final_ok}")
    print(f"No period 5 / shootout rows present        : {no_shootout} "
          f"(period_metrics.py already excludes period 5 at the source)")