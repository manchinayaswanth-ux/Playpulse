"""
data_processor.py
-----------------
Reads raw StatsBomb event JSON files from data/raw/statsbomb/,
flattens a curated set of fields into a tidy pandas DataFrame,
and saves the result to data/processed/events.csv.

Run from the PlayPulse project root:
    python backend/app/data_processor.py

Uses only: Python standard library + pandas.
"""

import json
import pathlib
import pandas as pd

# ---------------------------------------------------------------------------
# Paths — all relative to the PlayPulse project root so the script works
# regardless of where Python is installed, as long as it is launched from root.
# ---------------------------------------------------------------------------
PROJECT_ROOT   = pathlib.Path(__file__).resolve().parents[2]   # PlayPulse/
RAW_DIR        = PROJECT_ROOT / "data" / "raw" / "statsbomb"
PROCESSED_DIR  = PROJECT_ROOT / "data" / "processed"
OUTPUT_CSV     = PROCESSED_DIR / "events.csv"


# ---------------------------------------------------------------------------
# Field extractor
# ---------------------------------------------------------------------------
def extract_event(event: dict, match_id: str) -> dict:
    """
    Pull the required fields out of a single StatsBomb event dict.

    StatsBomb stores several fields as nested objects, e.g.
        "type": {"id": 30, "name": "Pass"}
    We always extract just the human-readable "name" sub-field.
    Location is stored as a [x, y] list; we keep it as a string so it
    survives the CSV round-trip without extra parsing.
    Missing fields are safely returned as None.
    """
    # Helper: drill into a nested dict and return the 'name' sub-key,
    # or None if the field (or the sub-key) is absent.
    def nested_name(key: str):
        obj = event.get(key)
        if isinstance(obj, dict):
            return obj.get("name")
        return None

    # location is a list [x, y] or absent
    raw_loc = event.get("location")
    location = str(raw_loc) if raw_loc is not None else None

    return {
        "match_id"        : match_id,
        "event_id"        : event.get("id"),           # UUID string
        "index"           : event.get("index"),         # sequential order in match
        "period"          : event.get("period"),        # 1 = 1st half, 2 = 2nd, etc.
        "timestamp"       : event.get("timestamp"),     # "HH:MM:SS.mmm"
        "minute"          : event.get("minute"),
        "second"          : event.get("second"),
        "event_type"      : nested_name("type"),        # e.g. "Pass", "Shot"
        "team"            : nested_name("team"),
        "player"          : nested_name("player"),      # None for non-player events
        "possession_team" : nested_name("possession_team"),
        "possession"      : event.get("possession"),    # possession sequence number
        "play_pattern"    : nested_name("play_pattern"),# e.g. "Regular Play"
        "location"        : location,                   # "[x, y]" or None
    }


# ---------------------------------------------------------------------------
# File loader
# ---------------------------------------------------------------------------
def load_match_events(filepath: pathlib.Path) -> list:
    """
    Load a single StatsBomb event JSON file and return a list of flattened
    event dicts, each tagged with the match_id derived from the filename.
    """
    # The filename (without extension) is the StatsBomb match ID
    match_id = filepath.stem                             # e.g. "3857255"

    with filepath.open(encoding="utf-8") as fh:
        raw_events = json.load(fh)                       # list of event dicts

    return [extract_event(ev, match_id) for ev in raw_events]


# ---------------------------------------------------------------------------
# Main pipeline
# ---------------------------------------------------------------------------
def main():
    # 1. Discover all JSON files in the raw directory
    json_files = sorted(RAW_DIR.glob("*.json"))
    if not json_files:
        print(f"[ERROR] No JSON files found in {RAW_DIR}")
        return

    print(f"Files found : {len(json_files)}")
    for f in json_files:
        print(f"  - {f.name}")

    # 2. Load and combine all match event files
    all_events = []
    for filepath in json_files:
        events = load_match_events(filepath)
        all_events.extend(events)
        print(f"  Loaded {len(events):>6,} events from {filepath.name}")

    # 3. Build the DataFrame
    df = pd.DataFrame(all_events)

    # Cast numeric columns to appropriate types (Int64 is nullable integer)
    int_cols = ["index", "period", "minute", "second", "possession"]
    for col in int_cols:
        df[col] = pd.to_numeric(df[col], errors="coerce").astype("Int64")

    print(f"\nTotal events : {len(df):,}")

    # 4. Print event-type breakdown
    print("\nEvent type counts:")
    type_counts = df["event_type"].value_counts()
    for event_type, count in type_counts.items():
        print(f"  {event_type:<35} {count:>6,}")

    # 5. Print teams found across all matches
    teams = sorted(df["team"].dropna().unique())
    print(f"\nTeams found ({len(teams)}):")
    for team in teams:
        print(f"  - {team}")

    # 6. Save to CSV
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    df.to_csv(OUTPUT_CSV, index=False, encoding="utf-8")
    print(f"\nSaved -> {OUTPUT_CSV}")
    print(f"Shape  : {df.shape[0]:,} rows x {df.shape[1]} columns")
    print(f"Columns: {list(df.columns)}")


if __name__ == "__main__":
    main()
