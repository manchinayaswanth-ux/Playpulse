"""
event_evidence.py
------------------
Step 13 — Event-Level Evidence Extraction.

Everything up to Step 12C tells us THAT a period was critical, and which
aggregate numbers made it so (goals, xG, shots, pressure counts, ...).
This file answers the next question: WHICH actual events made up that
period? It goes back to the raw StatsBomb JSON and pulls out the
individual goals, shots, key passes, pressure/counterpress actions,
interceptions, ball recoveries, and clearances that occurred during a
given match + team + time-period.

This is a deterministic evidence layer, not an explanation:
    - No LLM.
    - No machine learning.
    - No subjective language ("great pass", "dominant performance").
    - Every description is built mechanically from real event fields.
      If a field is absent, it is left out — never invented.

Pipeline this file sits at the end of:

    StatsBomb JSON
          |
    Period Metrics        (period_metrics.py)
          |
    Anomaly Score          (critical_periods.py)
          |
    Impact + Criticality   (criticality.py)
          |
    Event Evidence         (THIS FILE)

Data source:
    data/raw/statsbomb/*.json               (never modified)
    criticality.calculate_criticality()     (never modified/duplicated)

Uses only: Python standard library + pandas.
"""

import json
import pathlib
import sys

import pandas as pd

# Import the verified Step 12A/12B/12C modules without modifying them.
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from period_metrics import calculate_all_period_metrics, get_period_bucket   # noqa: E402
from critical_periods import calculate_critical_scores                       # noqa: E402
from criticality import calculate_criticality                                # noqa: E402

# ---------------------------------------------------------------------------
# Paths
# ---------------------------------------------------------------------------
PROJECT_ROOT = pathlib.Path(__file__).resolve().parents[2]   # PlayPulse/
RAW_DIR      = PROJECT_ROOT / "data" / "raw" / "statsbomb"

# Event types this file extracts evidence for.
EVIDENCE_EVENT_TYPES = {
    "Shot",          # -> "Goal" or "Shot" evidence rows
    "Pass",          # -> only passes tagged goal_assist/shot_assist/through_ball/cross/cut_back
    "Pressure",      # -> "Pressure" or "Counterpress" evidence rows
    "Interception",
    "Ball Recovery",
    "Clearance",
}


# ---------------------------------------------------------------------------
# Small defensive helpers (same pattern as the earlier Step files)
# ---------------------------------------------------------------------------
def _type_name(event: dict):
    """Return event['type']['name'], or None if absent."""
    return (event.get("type") or {}).get("name")


def _team_name(event: dict):
    """Return event['team']['name'], or None if absent."""
    return (event.get("team") or {}).get("name")


def _player_name(event: dict):
    """Return event['player']['name'], or 'Unknown player' if absent."""
    player = event.get("player")
    if isinstance(player, dict) and player.get("name"):
        return player["name"]
    return "Unknown player"


def _nested(event: dict, key: str) -> dict:
    """Return event[key] if it is a dict, otherwise an empty dict."""
    val = event.get(key)
    return val if isinstance(val, dict) else {}


def load_match_events(filepath: pathlib.Path) -> list:
    """
    Load a single raw StatsBomb match JSON file and return the raw list
    of event dicts, unmodified. The file itself is never written to.
    """
    with filepath.open(encoding="utf-8") as fh:
        return json.load(fh)


# ---------------------------------------------------------------------------
# Description builders — mechanical, deterministic, no subjective language
# ---------------------------------------------------------------------------
def _describe_shot(event: dict, shot: dict, player: str, is_goal: bool) -> str:
    xg = shot.get("statsbomb_xg")
    outcome = shot.get("outcome", {}).get("name")
    if is_goal:
        if xg is not None:
            return f"Goal by {player} (xG {xg:.2f})"
        return f"Goal by {player}"
    parts = []
    if xg is not None:
        parts.append(f"xG {xg:.2f}")
    if outcome:
        parts.append(outcome)
    detail = ", ".join(parts)
    return f"Shot by {player} ({detail})" if detail else f"Shot by {player}"


def _describe_pass(pass_obj: dict, player: str) -> str:
    tags = []
    if pass_obj.get("goal_assist"):
        tags.append("goal assist")
    if pass_obj.get("shot_assist"):
        tags.append("shot assist")
    if pass_obj.get("through_ball"):
        tags.append("through ball")
    if pass_obj.get("cross"):
        tags.append("cross")
    if pass_obj.get("cut_back"):
        tags.append("cut-back")

    tag_str = ", ".join(tags)
    if pass_obj.get("goal_assist"):
        return f"Pass by {player} led to a goal ({tag_str})"
    elif pass_obj.get("shot_assist"):
        return f"Pass by {player} created a shot ({tag_str})"
    else:
        return f"Pass by {player} ({tag_str})"


def _describe_pressure(event: dict, player: str, is_counterpress: bool) -> str:
    duration = event.get("duration")
    label = "Counterpress" if is_counterpress else "Pressure"
    if duration is not None:
        return f"{label} by {player} ({duration:.1f}s)"
    return f"{label} by {player}"


# ---------------------------------------------------------------------------
# Event extraction for one match + team + period bucket
# ---------------------------------------------------------------------------
def get_events_for_period(match_id: str, team_name: str, period_number: int,
                           raw_dir: pathlib.Path = RAW_DIR) -> list:
    """
    Return the raw StatsBomb events belonging to a single team, within a
    single time-period bucket, of a single match — using the exact same
    period-bucketing rule as period_metrics.py (imported, not reimplemented).
    """
    filepath = raw_dir / f"{match_id}.json"
    events = load_match_events(filepath)

    matching = []
    for ev in events:
        if _team_name(ev) != team_name:
            continue
        bucket = get_period_bucket(ev.get("period"), ev.get("minute"))
        if bucket is None:
            continue  # shootout (period 5) or unbucketable event
        if bucket[0] == period_number:
            matching.append(ev)
    return matching


# ---------------------------------------------------------------------------
# Build evidence rows for one period's events
# ---------------------------------------------------------------------------
def build_evidence_rows(events: list, match_id: str, team: str, period_label: str) -> list:
    """
    Turn a list of raw events (already filtered to one match/team/period)
    into a list of evidence dicts, one per qualifying event. Only events
    matching the categories in EVIDENCE_EVENT_TYPES are included, and
    within Pass events, only those carrying an assist/creative tag.
    """
    rows = []

    for ev in events:
        etype = _type_name(ev)
        if etype not in EVIDENCE_EVENT_TYPES:
            continue

        minute = ev.get("minute")
        player = _player_name(ev)

        if etype == "Shot":
            shot = _nested(ev, "shot")
            is_goal = shot.get("outcome", {}).get("name") == "Goal"
            rows.append({
                "match_id": match_id,
                "team": team,
                "period_label": period_label,
                "event_type": "Goal" if is_goal else "Shot",
                "minute": minute,
                "player": player,
                "xg": shot.get("statsbomb_xg"),
                "outcome": shot.get("outcome", {}).get("name"),
                "description": _describe_shot(ev, shot, player, is_goal),
            })

        elif etype == "Pass":
            pass_obj = _nested(ev, "pass")
            has_evidence_tag = any(
                pass_obj.get(flag) for flag in
                ("goal_assist", "shot_assist", "through_ball", "cross", "cut_back")
            )
            if not has_evidence_tag:
                continue
            rows.append({
                "match_id": match_id,
                "team": team,
                "period_label": period_label,
                "event_type": "Pass",
                "minute": minute,
                "player": player,
                "xg": None,
                "outcome": pass_obj.get("outcome", {}).get("name"),
                "description": _describe_pass(pass_obj, player),
            })

        elif etype == "Pressure":
            is_counterpress = ev.get("counterpress") is True
            rows.append({
                "match_id": match_id,
                "team": team,
                "period_label": period_label,
                "event_type": "Counterpress" if is_counterpress else "Pressure",
                "minute": minute,
                "player": player,
                "xg": None,
                "outcome": None,
                "description": _describe_pressure(ev, player, is_counterpress),
            })

        elif etype == "Interception":
            rows.append({
                "match_id": match_id,
                "team": team,
                "period_label": period_label,
                "event_type": "Interception",
                "minute": minute,
                "player": player,
                "xg": None,
                "outcome": None,
                "description": f"Interception by {player}",
            })

        elif etype == "Ball Recovery":
            rows.append({
                "match_id": match_id,
                "team": team,
                "period_label": period_label,
                "event_type": "Ball Recovery",
                "minute": minute,
                "player": player,
                "xg": None,
                "outcome": None,
                "description": f"Ball recovery by {player}",
            })

        elif etype == "Clearance":
            rows.append({
                "match_id": match_id,
                "team": team,
                "period_label": period_label,
                "event_type": "Clearance",
                "minute": minute,
                "player": player,
                "xg": None,
                "outcome": None,
                "description": f"Clearance by {player}",
            })

    rows.sort(key=lambda r: (r["minute"] if r["minute"] is not None else -1))
    return rows


# ---------------------------------------------------------------------------
# Top-level: evidence for the N most critical periods
# ---------------------------------------------------------------------------
def generate_evidence_for_top_periods(criticality_df: pd.DataFrame, top_n: int = 5,
                                       raw_dir: pathlib.Path = RAW_DIR):
    """
    For the top_n most critical periods (by final_criticality), extract
    their real StatsBomb events and build evidence rows for each.

    Returns:
        top_periods : DataFrame of the top_n criticality rows (unchanged
                       columns from criticality.calculate_criticality()).
        evidence_df : DataFrame of every evidence row found across those
                       top_n periods (columns: match_id, team,
                       period_label, event_type, minute, player, xg,
                       outcome, description).
    """
    top_periods = (
        criticality_df.sort_values("final_criticality", ascending=False)
        .head(top_n)
        .reset_index(drop=True)
    )

    all_rows = []
    for _, period_row in top_periods.iterrows():
        events = get_events_for_period(
            period_row["match_id"], period_row["team"], period_row["period_number"], raw_dir
        )
        all_rows.extend(
            build_evidence_rows(events, period_row["match_id"], period_row["team"], period_row["period_label"])
        )

    evidence_cols = ["match_id", "team", "period_label", "event_type", "minute", "player", "xg", "outcome", "description"]
    evidence_df = pd.DataFrame(all_rows, columns=evidence_cols)
    return top_periods, evidence_df


# ---------------------------------------------------------------------------
# Manual test
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    period_df = calculate_all_period_metrics()
    scored_df = calculate_critical_scores(period_df)
    criticality_df = calculate_criticality(scored_df)

    TOP_N = 5
    top_periods, evidence_df = generate_evidence_for_top_periods(criticality_df, top_n=TOP_N)

    # Readable "TeamA vs TeamB" label per match, from teams actually present.
    match_labels = {
        mid: " vs ".join(sorted(criticality_df[criticality_df["match_id"] == mid]["team"].unique()))
        for mid in criticality_df["match_id"].unique()
    }

    print("=" * 70)
    print(f"PLAYPULSE — EVENT-LEVEL EVIDENCE (Step 13) — top {TOP_N} critical periods")
    print("=" * 70)

    for i, period_row in top_periods.iterrows():
        print(f"\n[{i + 1}] Critical Period")
        print("-" * 40)
        print(f"Match             : {match_labels[period_row['match_id']]} ({period_row['match_id']})")
        print(f"Team              : {period_row['team']}")
        print(f"Period            : {period_row['period_label']} "
              f"(minute {period_row['start_minute']}-{period_row['end_minute']})")
        print(f"Final criticality : {period_row['final_criticality']:.3f}")
        print(f"Goals             : {period_row['goals']}")
        print(f"Shots             : {period_row['shots']}")
        print(f"xG                : {period_row['total_xg']:.2f}")

        period_evidence = evidence_df[
            (evidence_df["match_id"] == period_row["match_id"]) &
            (evidence_df["team"] == period_row["team"]) &
            (evidence_df["period_label"] == period_row["period_label"])
        ]

        print("\nEVENT EVIDENCE")
        if period_evidence.empty:
            print("  (no qualifying evidence events in this period)")
        else:
            for _, ev in period_evidence.iterrows():
                print(f"  [{ev['minute']}'] [{ev['event_type']}] [{ev['player']}] {ev['description']}")

    print("\n" + "=" * 70)
    print("SUMMARY")
    print("=" * 70)
    print(f"Total evidence events    : {len(evidence_df)}")
    print(f"Critical periods analyzed: {TOP_N}")