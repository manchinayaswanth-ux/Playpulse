"""
metrics.py
----------
Step 9 — Reusable, match-level football metrics calculated directly from
the raw StatsBomb event JSON files.
Step 11 — Match statistics now exclude the penalty shootout (period 5).

Scope (per Step 9 only):
    - Attack   : shots, goals, total_xg, average_xg_per_shot
    - Passing  : total_passes, successful_passes, pass_accuracy
    - Carry    : carries
    - Defense  : pressure_events, pressure_duration, counterpressures,
                 interceptions, ball_recoveries, clearances

NOT included yet (future steps):
    - Combined performance score
    - Critical period detection
    - Progressive passes
    - Separate shootout metrics

Period reference (confirmed against raw StatsBomb data in Step 10):
    period 1 = first half
    period 2 = second half
    period 3 = first extra-time half
    period 4 = second extra-time half
    period 5 = penalty shootout

IMPORTANT: period == 5 is the ONLY reliable marker for a shootout event.
Regular in-game penalties (periods 1-4) also carry shot.type.name ==
"Penalty", so that field must never be used to filter out the shootout —
doing so would incorrectly remove real match penalties too. All match
statistics below therefore explicitly exclude period 5 while keeping
every period-1-to-4 event, including in-game penalties, untouched.

Data source:
    data/raw/statsbomb/*.json   (raw files are NEVER modified)

Uses only: Python standard library + pandas.
"""

import json
import pathlib
import pandas as pd

# ---------------------------------------------------------------------------
# Paths
# ---------------------------------------------------------------------------
PROJECT_ROOT = pathlib.Path(__file__).resolve().parents[2]   # PlayPulse/
RAW_DIR      = PROJECT_ROOT / "data" / "raw" / "statsbomb"


# ---------------------------------------------------------------------------
# Small defensive helpers
# ---------------------------------------------------------------------------
def _type_name(event: dict) -> str | None:
    """Return event['type']['name'], or None if absent."""
    return (event.get("type") or {}).get("name")


def _team_name(event: dict) -> str | None:
    """Return event['team']['name'], or None if absent."""
    return (event.get("team") or {}).get("name")


def _nested(event: dict, key: str) -> dict:
    """
    Return event[key] if it is a dict, otherwise an empty dict.
    Lets callers safely chain .get() without checking for None first.
    """
    val = event.get(key)
    return val if isinstance(val, dict) else {}


# ---------------------------------------------------------------------------
# Loading
# ---------------------------------------------------------------------------
def load_match_events(filepath: pathlib.Path) -> list:
    """
    Load a single raw StatsBomb match JSON file and return the raw list
    of event dicts, unmodified. The file itself is never written to.
    """
    with filepath.open(encoding="utf-8") as fh:
        return json.load(fh)


# ---------------------------------------------------------------------------
# Per-team metric calculation
# ---------------------------------------------------------------------------
def calculate_team_metrics(events: list, team_name: str, match_id: str) -> dict:
    """
    Calculate all Step 9 match-level metrics for a single team within a
    single match's event list.

    events    : full list of raw event dicts for the match (both teams)
    team_name : the team to calculate metrics for
    match_id  : StatsBomb match id, stored on the output row

    NOTE: Match statistics represent regulation + extra time only.
    Penalty-shootout events (period == 5) are excluded here, before any
    metric is calculated, so every metric below is automatically shootout-
    free. In-game penalties (periods 1-4) are NOT excluded — only period 5
    is a shootout.
    """
    # Only events belonging to this team, and only regulation/extra-time
    # play (period 1-4). Period 5 = penalty shootout, excluded from all
    # match statistics per Step 11.
    team_events = [
        ev for ev in events
        if _team_name(ev) == team_name and ev.get("period") != 5
    ]

    # -----------------------------------------------------------------
    # ATTACK
    # -----------------------------------------------------------------
    shot_events = [ev for ev in team_events if _type_name(ev) == "Shot"]
    shots = len(shot_events)

    goals = sum(
        1 for ev in shot_events
        if _nested(ev, "shot").get("outcome", {}).get("name") == "Goal"
    )

    total_xg = sum(
        _nested(ev, "shot").get("statsbomb_xg") or 0
        for ev in shot_events
    )

    average_xg_per_shot = (total_xg / shots) if shots > 0 else 0

    # -----------------------------------------------------------------
    # PASSING
    # -----------------------------------------------------------------
    pass_events = [ev for ev in team_events if _type_name(ev) == "Pass"]
    total_passes = len(pass_events)

    # In this StatsBomb dataset, pass.outcome is present ONLY for
    # unsuccessful passes (Incomplete / Out / Unknown / Pass Offside).
    # A completed pass simply does not have an "outcome" key at all.
    successful_passes = sum(
        1 for ev in pass_events
        if "outcome" not in _nested(ev, "pass")
    )

    pass_accuracy = (
        (successful_passes / total_passes * 100) if total_passes > 0 else 0
    )

    # -----------------------------------------------------------------
    # CARRY
    # -----------------------------------------------------------------
    carries = sum(1 for ev in team_events if _type_name(ev) == "Carry")

    # -----------------------------------------------------------------
    # DEFENSE
    # -----------------------------------------------------------------
    pressure_events_list = [ev for ev in team_events if _type_name(ev) == "Pressure"]
    pressure_events = len(pressure_events_list)

    # duration is a top-level field on the event itself (Pressure has no
    # nested "pressure" sub-object in this dataset — confirmed in Step 8).
    pressure_duration = sum(ev.get("duration") or 0 for ev in pressure_events_list)

    # counterpress is absent on normal pressure events — that is expected,
    # not missing/bad data. Only count it when explicitly True.
    counterpressures = sum(
        1 for ev in pressure_events_list
        if ev.get("counterpress") is True
    )

    interceptions = sum(1 for ev in team_events if _type_name(ev) == "Interception")
    ball_recoveries = sum(1 for ev in team_events if _type_name(ev) == "Ball Recovery")
    clearances = sum(1 for ev in team_events if _type_name(ev) == "Clearance")

    return {
        "match_id": match_id,
        "team": team_name,
        "shots": shots,
        "goals": goals,
        "total_xg": total_xg,
        "average_xg_per_shot": average_xg_per_shot,
        "total_passes": total_passes,
        "successful_passes": successful_passes,
        "pass_accuracy": pass_accuracy,
        "carries": carries,
        "pressure_events": pressure_events,
        "pressure_duration": pressure_duration,
        "counterpressures": counterpressures,
        "interceptions": interceptions,
        "ball_recoveries": ball_recoveries,
        "clearances": clearances,
    }


# ---------------------------------------------------------------------------
# All matches / all teams
# ---------------------------------------------------------------------------
def calculate_all_metrics(raw_dir: pathlib.Path = RAW_DIR) -> pd.DataFrame:
    """
    Load every raw StatsBomb match file in raw_dir, calculate Step 9
    metrics for every team in every match, and return one combined
    pandas DataFrame with one row per (match_id, team).
    """
    json_files = sorted(raw_dir.glob("*.json"))
    if not json_files:
        print(f"[ERROR] No JSON files found in {raw_dir}")
        return pd.DataFrame()

    rows = []
    for filepath in json_files:
        match_id = filepath.stem                      # e.g. "3857255"
        events = load_match_events(filepath)

        # Discover the teams present in this match from the events
        # themselves, rather than hardcoding team names.
        teams = sorted({t for t in (_team_name(ev) for ev in events) if t})

        for team_name in teams:
            rows.append(calculate_team_metrics(events, team_name, match_id))

    return pd.DataFrame(rows)


# ---------------------------------------------------------------------------
# Manual test
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    df = calculate_all_metrics()

    pd.set_option("display.width", 160)
    pd.set_option("display.max_columns", None)

    print("=" * 70)
    print("PLAYPULSE — MATCH-LEVEL METRICS (Step 9)")
    print("=" * 70)
    print(df)

    print("\n" + "=" * 70)
    print("SUMMARY")
    print("=" * 70)
    print(f"Total rows    : {len(df)}")
    print(f"Matches       : {df['match_id'].nunique()}")
    print(f"Teams         : {df['team'].nunique()}")

    print("\n" + "=" * 70)
    print("PER-TEAM METRIC SUMMARY")
    print("=" * 70)
    for _, row in df.iterrows():
        print(f"\nMatch {row['match_id']} — {row['team']}")
        print(f"  Shots               : {row['shots']}")
        print(f"  Goals               : {row['goals']}")
        print(f"  Total xG            : {row['total_xg']:.2f}")
        print(f"  Avg xG / shot       : {row['average_xg_per_shot']:.3f}")
        print(f"  Total passes        : {row['total_passes']}")
        print(f"  Successful passes   : {row['successful_passes']}")
        print(f"  Pass accuracy       : {row['pass_accuracy']:.1f}%")
        print(f"  Carries             : {row['carries']}")
        print(f"  Pressure events     : {row['pressure_events']}")
        print(f"  Pressure duration   : {row['pressure_duration']:.1f}s")
        print(f"  Counterpressures    : {row['counterpressures']}")
        print(f"  Interceptions       : {row['interceptions']}")
        print(f"  Ball recoveries     : {row['ball_recoveries']}")
        print(f"  Clearances          : {row['clearances']}")