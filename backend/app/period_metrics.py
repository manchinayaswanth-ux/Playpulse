"""
period_metrics.py
------------------
Step 12A — Transform raw StatsBomb events into TIME-PERIOD team metrics.

This is the same metric set as metrics.py (shots, goals, xG, passing,
carries, pressure/defense), but calculated separately for each time-period
bucket within a match instead of one total per team per match.

This file does NOT:
    - detect critical periods
    - calculate a combined performance score
    - calculate progressive passes
    - build the API or frontend
It only produces the period-bucketed metrics table those future steps will
consume.

==============================================================================
TIME-PERIOD BUCKETING RULE
==============================================================================
StatsBomb's `minute` field keeps counting through stoppage time (e.g. a
first-half event can have minute=52, a second-half event minute=102), so
minute alone cannot be used to bucket events — a naive `minute > 45` split
would incorrectly move first-half stoppage-time events into the second half.

Instead, each event's StatsBomb `period` is used to pick the correct half
first, and `minute` is only used to sub-divide *within* that half:

    StatsBomb period 1 (first half)        -> 0-15 / 15-30 / 30-45 (incl. stoppage)
        minute  < 15                       -> 0-15
        15 <= minute < 30                  -> 15-30
        minute >= 30 (includes stoppage)   -> 30-45 (incl. stoppage)

    StatsBomb period 2 (second half)       -> 45-60 / 60-75 / 75-90 (incl. stoppage)
        minute  < 60                       -> 45-60
        60 <= minute < 75                  -> 60-75
        minute >= 75 (includes stoppage)   -> 75-90 (incl. stoppage)

    StatsBomb period 3 (extra time, 1st half) -> single bucket: 90-105
    StatsBomb period 4 (extra time, 2nd half) -> single bucket: 105-120

    StatsBomb period 5 (penalty shootout)     -> EXCLUDED entirely

NOTE: the two labels above are explicitly suffixed "(incl. stoppage)"
because they are the two buckets that absorb each half's added time —
e.g. a second-half event at minute=100 (deep stoppage time) still lands
in "75-90 (incl. stoppage)", not a nonexistent later bucket. The other
labels (0-15, 15-30, 45-60, 60-75, 90-105, 105-120) never receive
stoppage-time events under this rule, so they are left unsuffixed.

Extra-time buckets (90-105, 105-120) are only produced for matches whose
raw data actually contains period 3 / period 4 events. A normal 90-minute
match therefore only ever has the first six buckets.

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
# Small defensive helpers (same pattern as metrics.py)
# ---------------------------------------------------------------------------
def _type_name(event: dict) -> str | None:
    """Return event['type']['name'], or None if absent."""
    return (event.get("type") or {}).get("name")


def _team_name(event: dict) -> str | None:
    """Return event['team']['name'], or None if absent."""
    return (event.get("team") or {}).get("name")


def _nested(event: dict, key: str) -> dict:
    """Return event[key] if it is a dict, otherwise an empty dict."""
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
# Period bucketing
# ---------------------------------------------------------------------------
def get_period_bucket(period, minute):
    """
    Map a StatsBomb (period, minute) pair to a time-period bucket.

    Returns a tuple:
        (period_number, period_label, start_minute, end_minute)
    or None if the event cannot be / should not be bucketed
    (missing minute, unrecognised period, or period 5 = shootout).

    period_number is the display order of the bucket (1-8), NOT the raw
    StatsBomb `period` value.
    """
    if minute is None:
        return None

    if period == 1:
        if minute < 15:
            return (1, "0-15", 0, 15)
        elif minute < 30:
            return (2, "15-30", 15, 30)
        else:
            # Includes first-half stoppage time (minute >= 30, e.g. 46, 52)
            return (3, "30-45 (incl. stoppage)", 30, 45)

    elif period == 2:
        if minute < 60:
            return (4, "45-60", 45, 60)
        elif minute < 75:
            return (5, "60-75", 60, 75)
        else:
            # Includes second-half stoppage time (minute >= 75, e.g. 97, 102)
            return (6, "75-90 (incl. stoppage)", 75, 90)

    elif period == 3:
        # First extra-time half is kept as one bucket (not sub-divided),
        # covering the whole half including its own stoppage time.
        return (7, "90-105", 90, 105)

    elif period == 4:
        # Second extra-time half, same rule as period 3.
        return (8, "105-120", 105, 120)

    elif period == 5:
        # Penalty shootout — excluded completely from period metrics.
        return None

    else:
        # Unrecognised/missing period value — do not guess.
        return None


# ---------------------------------------------------------------------------
# Per-team, per-period metric calculation
# ---------------------------------------------------------------------------
def calculate_period_team_metrics(
    events: list,
    team_name: str,
    match_id: str,
    period_number: int,
    period_label: str,
    start_minute: int,
    end_minute: int,
) -> dict:
    """
    Calculate the Step 12 metric set for one team, within one time-period
    bucket of one match.

    events : events ALREADY filtered down to this team and this bucket.
    """
    shot_events = [ev for ev in events if _type_name(ev) == "Shot"]
    shots = len(shot_events)

    goals = sum(
        1 for ev in shot_events
        if _nested(ev, "shot").get("outcome", {}).get("name") == "Goal"
    )

    total_xg = sum(
        _nested(ev, "shot").get("statsbomb_xg") or 0
        for ev in shot_events
    )

    pass_events = [ev for ev in events if _type_name(ev) == "Pass"]
    total_passes = len(pass_events)

    # pass.outcome is present ONLY for unsuccessful passes in this dataset;
    # a completed pass has no "outcome" key at all (confirmed in Step 8/9).
    successful_passes = sum(
        1 for ev in pass_events
        if "outcome" not in _nested(ev, "pass")
    )

    pass_accuracy = (
        (successful_passes / total_passes * 100) if total_passes > 0 else 0
    )

    carries = sum(1 for ev in events if _type_name(ev) == "Carry")

    pressure_events_list = [ev for ev in events if _type_name(ev) == "Pressure"]
    pressure_events = len(pressure_events_list)

    # duration is a top-level field on the event itself (Pressure has no
    # nested "pressure" sub-object in this dataset).
    pressure_duration = sum(ev.get("duration") or 0 for ev in pressure_events_list)

    # counterpress is absent on normal pressure events — expected, not an
    # error. Only count it when explicitly True.
    counterpressures = sum(
        1 for ev in pressure_events_list
        if ev.get("counterpress") is True
    )

    interceptions = sum(1 for ev in events if _type_name(ev) == "Interception")
    ball_recoveries = sum(1 for ev in events if _type_name(ev) == "Ball Recovery")
    clearances = sum(1 for ev in events if _type_name(ev) == "Clearance")

    return {
        "match_id": match_id,
        "team": team_name,
        "period_number": period_number,
        "period_label": period_label,
        "start_minute": start_minute,
        "end_minute": end_minute,
        "shots": shots,
        "goals": goals,
        "total_xg": total_xg,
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
# All matches / all teams / all periods
# ---------------------------------------------------------------------------
def calculate_all_period_metrics(raw_dir: pathlib.Path = RAW_DIR) -> pd.DataFrame:
    """
    Load every raw StatsBomb match file in raw_dir and calculate Step 12
    time-period metrics for every team, for every period bucket that
    actually occurs in that match. Returns one combined DataFrame with
    one row per (match_id, team, period_label).
    """
    json_files = sorted(raw_dir.glob("*.json"))
    if not json_files:
        print(f"[ERROR] No JSON files found in {raw_dir}")
        return pd.DataFrame()

    rows = []
    for filepath in json_files:
        match_id = filepath.stem                      # e.g. "3857255"
        events = load_match_events(filepath)

        teams = sorted({t for t in (_team_name(ev) for ev in events) if t})

        # Tag every eligible event (period 1-4 only) with its bucket once,
        # and record which buckets actually occur in this match (so a
        # normal 90-minute match never gets fake extra-time buckets).
        tagged_events = []
        buckets_in_match = {}   # period_number -> bucket tuple
        for ev in events:
            bucket = get_period_bucket(ev.get("period"), ev.get("minute"))
            if bucket is None:
                continue  # shootout (period 5) or unbucketable event
            tagged_events.append((ev, bucket))
            buckets_in_match.setdefault(bucket[0], bucket)

        ordered_buckets = [buckets_in_match[k] for k in sorted(buckets_in_match)]

        for team_name in teams:
            for bucket in ordered_buckets:
                period_number, period_label, start_minute, end_minute = bucket
                bucket_events = [
                    ev for ev, b in tagged_events
                    if b == bucket and _team_name(ev) == team_name
                ]
                rows.append(
                    calculate_period_team_metrics(
                        bucket_events, team_name, match_id,
                        period_number, period_label, start_minute, end_minute,
                    )
                )

    return pd.DataFrame(rows)


# ---------------------------------------------------------------------------
# Manual test
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    df = calculate_all_period_metrics()

    pd.set_option("display.width", 180)
    pd.set_option("display.max_columns", None)
    pd.set_option("display.max_rows", None)

    print("=" * 70)
    print("PLAYPULSE — TIME-PERIOD METRICS (Step 12A)")
    print("=" * 70)
    print(df)

    print("\n" + "=" * 70)
    print("SUMMARY")
    print("=" * 70)
    print(f"Total rows      : {len(df)}")
    print(f"Matches         : {df['match_id'].nunique()}")
    print(f"Teams           : {df['team'].nunique()}")
    print(f"Time periods    : {df['period_label'].nunique()} distinct labels "
          f"({sorted(df['period_label'].unique(), key=lambda l: df[df['period_label']==l]['period_number'].iloc[0])})")

    print("\n" + "=" * 70)
    print("READABLE SUMMARY PER MATCH / TEAM / PERIOD")
    print("=" * 70)
    for match_id in sorted(df["match_id"].unique()):
        match_df = df[df["match_id"] == match_id]
        for team in sorted(match_df["team"].unique()):
            team_df = match_df[match_df["team"] == team].sort_values("period_number")
            print(f"\nMatch {match_id} — {team}")
            for _, row in team_df.iterrows():
                print(f"\n  {row['period_label']} (minute {row['start_minute']}-{row['end_minute']}):")
                print(f"    Shots               : {row['shots']}")
                print(f"    Goals               : {row['goals']}")
                print(f"    Total xG            : {row['total_xg']:.2f}")
                print(f"    Total passes        : {row['total_passes']}")
                print(f"    Successful passes   : {row['successful_passes']}")
                print(f"    Pass accuracy       : {row['pass_accuracy']:.1f}%")
                print(f"    Carries             : {row['carries']}")
                print(f"    Pressure events     : {row['pressure_events']}")
                print(f"    Pressure duration   : {row['pressure_duration']:.1f}s")
                print(f"    Counterpressures    : {row['counterpressures']}")
                print(f"    Interceptions       : {row['interceptions']}")
                print(f"    Ball recoveries     : {row['ball_recoveries']}")
                print(f"    Clearances          : {row['clearances']}")