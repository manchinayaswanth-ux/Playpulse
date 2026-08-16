"""
critical_periods.py
--------------------
Step 12B — Critical Period Detection.

Takes the time-period metrics produced by period_metrics.py and scores
each (match, team, period) by how unusual it was compared with that same
team's OTHER periods in the SAME match. This is a relative, within-team
comparison, not a global ranking of raw values — a team that averages
20 passes/period looks very different from one that averages 100, so
every metric is z-score normalized within its own (match_id, team) group
before anything is compared.

This file does NOT:
    - use machine learning or an LLM
    - build the API or frontend
    - judge whether a period was "good" or "bad" for the team — it only
      flags periods that were unusually ACTIVE / DIFFERENT relative to
      that team's own baseline. Interpretation of whether a defensive
      spike is a good sign (resilience) or a bad sign (under siege) is
      left to a later "why" / explanation step.

==============================================================================
METHOD
==============================================================================
1. For each of the 10 input signals below, calculate a z-score PER
   (match_id, team) GROUP — i.e. compare each period only against that
   same team's other periods in that same match:

       z = (value - group_mean) / group_std        (population std)

   If a metric has zero variance across a team's periods (every period
   identical, or the team only has one period), its z-score is defined
   as 0 for every row rather than dividing by zero.

2. The 10 signals are grouped into 4 component scores (signed averages
   of their z-scores, so direction — surge vs. drop — is preserved):

       attack_score              = mean(z_shots, z_total_xg, z_goals)
       passing_score              = z_pass_accuracy
       possession_score           = z_carries
       defensive_intensity_score  = mean(z_pressure_events,
                                          z_counterpressures,
                                          z_interceptions,
                                          z_ball_recoveries,
                                          z_clearances)

3. critical_score = mean of the ABSOLUTE VALUE of the 4 component
   scores. Using absolute value is intentional: both a big surge and a
   big collapse in a metric make that period noteworthy/critical, so
   the overall score should not treat them as opposites cancelling out.
   The signed component scores (and the reason field) preserve the
   direction of the swing, so nothing about "surge vs. drop" is lost.

4. A human-readable `reason` field lists the individual metrics whose
   |z-score| exceeds REASON_Z_THRESHOLD, ordered by how unusual they
   were, with the team's own actual value and direction — never an
   invented number.

Data source: the DataFrame returned by period_metrics.calculate_all_period_metrics().
Uses only: Python standard library + pandas.
"""

import pathlib
import sys

import pandas as pd

# Import the verified Step 12A module without modifying it.
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from period_metrics import calculate_all_period_metrics  # noqa: E402

# ---------------------------------------------------------------------------
# Signal configuration
# ---------------------------------------------------------------------------
ATTACK_METRICS = ["shots", "total_xg", "goals"]
PASSING_METRICS = ["pass_accuracy"]
POSSESSION_METRICS = ["carries"]
DEFENSE_METRICS = [
    "pressure_events",
    "counterpressures",
    "interceptions",
    "ball_recoveries",
    "clearances",
]
ALL_METRICS = ATTACK_METRICS + PASSING_METRICS + POSSESSION_METRICS + DEFENSE_METRICS

METRIC_LABELS = {
    "shots": "shots",
    "total_xg": "xG",
    "goals": "goals",
    "pass_accuracy": "pass accuracy",
    "carries": "carries",
    "pressure_events": "pressure events",
    "counterpressures": "counterpressures",
    "interceptions": "interceptions",
    "ball_recoveries": "ball recoveries",
    "clearances": "clearances",
}

# A period must be at least this many standard deviations away from the
# team's own baseline for a metric to be called out in the reason field.
REASON_Z_THRESHOLD = 1.0


def _format_value(metric: str, value) -> str:
    """Format a raw metric value for the human-readable reason text."""
    if metric == "total_xg":
        return f"{value:.2f} xG"
    if metric == "pass_accuracy":
        return f"{value:.1f}% pass accuracy"
    return f"{int(value)} {METRIC_LABELS[metric]}"


# ---------------------------------------------------------------------------
# Z-score helper
# ---------------------------------------------------------------------------
def _zscore(series: pd.Series) -> pd.Series:
    """
    Population z-score of a pandas Series. Returns all zeros if the
    series has zero variance (or only one value), instead of dividing
    by zero / producing NaN.
    """
    std = series.std(ddof=0)
    if not std or pd.isna(std):
        return pd.Series([0.0] * len(series), index=series.index)
    return (series - series.mean()) / std


# ---------------------------------------------------------------------------
# Reason text
# ---------------------------------------------------------------------------
def _build_reason(row: pd.Series) -> str:
    """
    Build a transparent, data-driven explanation of why a period's score
    is high or low: every metric whose z-score exceeds REASON_Z_THRESHOLD,
    most unusual first, using the team's own real value for that period.
    """
    entries = []
    for metric in ALL_METRICS:
        z = row[f"z_{metric}"]
        if abs(z) >= REASON_Z_THRESHOLD:
            direction = "above" if z > 0 else "below"
            entries.append(
                (
                    abs(z),
                    f"{_format_value(metric, row[metric])} "
                    f"({direction} this team's own match average, z={z:+.2f})",
                )
            )

    if not entries:
        return "No individual metric deviates significantly from this team's own baseline for the match."

    entries.sort(key=lambda pair: -pair[0])
    return "; ".join(text for _, text in entries)


# ---------------------------------------------------------------------------
# Main scoring function
# ---------------------------------------------------------------------------
def calculate_critical_scores(period_df: pd.DataFrame) -> pd.DataFrame:
    """
    Given the period-level metrics DataFrame from period_metrics.py,
    return a new DataFrame with z-scores, component scores, an overall
    critical_score, and a human-readable reason for every
    (match_id, team, period) row.

    Normalization is done PER (match_id, team) GROUP, so a period is
    only ever compared against that same team's other periods in that
    same match — never against the opponent, and never across matches.
    """
    df = period_df.copy()

    # 1. Per-metric z-scores, computed within each (match_id, team) group.
    for metric in ALL_METRICS:
        df[f"z_{metric}"] = (
            df.groupby(["match_id", "team"])[metric]
            .transform(_zscore)
        )

    # 2. Component scores (signed averages of their underlying z-scores).
    df["attack_score"] = df[[f"z_{m}" for m in ATTACK_METRICS]].mean(axis=1)
    df["passing_score"] = df[f"z_{PASSING_METRICS[0]}"]
    df["possession_score"] = df[f"z_{POSSESSION_METRICS[0]}"]
    df["defensive_intensity_score"] = df[[f"z_{m}" for m in DEFENSE_METRICS]].mean(axis=1)

    # 3. Overall critical score = mean absolute component score.
    df["critical_score"] = df[
        ["attack_score", "passing_score", "possession_score", "defensive_intensity_score"]
    ].abs().mean(axis=1)

    # 4. Human-readable reason.
    df["reason"] = df.apply(_build_reason, axis=1)

    # Column order: identity -> score -> components -> reason -> raw metrics -> z-scores
    ordered_cols = (
        ["match_id", "team", "period_number", "period_label", "start_minute", "end_minute"]
        + ["critical_score", "attack_score", "passing_score", "possession_score", "defensive_intensity_score"]
        + ["reason"]
        + ALL_METRICS
        + [f"z_{m}" for m in ALL_METRICS]
    )
    return df[ordered_cols]


# ---------------------------------------------------------------------------
# Manual test
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    period_df = calculate_all_period_metrics()
    scored_df = calculate_critical_scores(period_df)

    pd.set_option("display.width", 200)
    pd.set_option("display.max_columns", None)
    pd.set_option("display.max_rows", None)

    print("=" * 70)
    print("PLAYPULSE — CRITICAL PERIOD SCORES (Step 12B)")
    print("=" * 70)
    summary_cols = [
        "match_id", "team", "period_label", "critical_score",
        "attack_score", "passing_score", "possession_score", "defensive_intensity_score",
    ]
    print(scored_df[summary_cols].round(3))

    # Build a readable "TeamA vs TeamB" label for each match, from the
    # teams actually present in that match's rows (no hardcoded names).
    match_labels = {
        mid: " vs ".join(sorted(scored_df[scored_df["match_id"] == mid]["team"].unique()))
        for mid in scored_df["match_id"].unique()
    }

    print("\n" + "=" * 70)
    print("MOST CRITICAL PERIODS (ranked by critical_score, descending)")
    print("=" * 70)

    ranked = scored_df.sort_values("critical_score", ascending=False).reset_index(drop=True)

    for i, row in ranked.iterrows():
        print(f"\n[{i + 1}] Critical Period")
        print("-" * 40)
        print(f"Match         : {match_labels[row['match_id']]} ({row['match_id']})")
        print(f"Team          : {row['team']}")
        print(f"Period        : {row['period_label']} (minute {row['start_minute']}-{row['end_minute']})")
        print(f"Critical score: {row['critical_score']:.3f}")
        print(f"  attack_score              = {row['attack_score']:+.3f}")
        print(f"  passing_score             = {row['passing_score']:+.3f}")
        print(f"  possession_score          = {row['possession_score']:+.3f}")
        print(f"  defensive_intensity_score = {row['defensive_intensity_score']:+.3f}")
        print("Why critical?")
        if row["reason"].startswith("No individual metric"):
            print(f"  {row['reason']}")
        else:
            for part in row["reason"].split("; "):
                print(f"  ✓ {part}")