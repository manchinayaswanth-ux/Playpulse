"""
inspect_data.py
---------------
Step 7 — Inspect data/processed/events.csv.

Purpose:
    Understand the dataset before deciding which football metrics
    PlayPulse can reliably calculate.

Run from the PlayPulse project root:
    backend\.venv\Scripts\python.exe backend\app\inspect_data.py

Uses only: Python standard library + pandas.
"""

import pathlib
import pandas as pd

# ---------------------------------------------------------------------------
# Path setup — resolves correctly when run from PlayPulse project root
# ---------------------------------------------------------------------------
PROJECT_ROOT = pathlib.Path(__file__).resolve().parents[2]
CSV_PATH     = PROJECT_ROOT / "data" / "processed" / "events.csv"

SEP = "=" * 60

def section(title):
    print(f"\n{SEP}")
    print(f"  {title}")
    print(SEP)

# ---------------------------------------------------------------------------
# Load
# ---------------------------------------------------------------------------
df = pd.read_csv(CSV_PATH)

# ---------------------------------------------------------------------------
# 1. Dataset rows and columns
# ---------------------------------------------------------------------------
section("1. DATASET DIMENSIONS")
print(f"  Rows    : {len(df):,}")
print(f"  Columns : {df.shape[1]}")

# ---------------------------------------------------------------------------
# 2. Column names
# ---------------------------------------------------------------------------
section("2. COLUMN NAMES")
for i, col in enumerate(df.columns, 1):
    print(f"  {i:>2}. {col}")

# ---------------------------------------------------------------------------
# 3. Number of unique matches
# ---------------------------------------------------------------------------
section("3. NUMBER OF UNIQUE MATCHES")
print(f"  {df['match_id'].nunique()} matches")

# ---------------------------------------------------------------------------
# 4. Match IDs
# ---------------------------------------------------------------------------
section("4. MATCH IDs")
for mid in sorted(df["match_id"].unique()):
    count = len(df[df["match_id"] == mid])
    print(f"  {mid}  ({count:,} events)")

# ---------------------------------------------------------------------------
# 5. Event types with counts, descending
# ---------------------------------------------------------------------------
section("5. EVENT TYPES (count, descending)")
etype_counts = df["event_type"].value_counts()
print(f"  {'event_type':<35}  {'count':>6}  {'%':>5}")
print(f"  {'-'*35}  {'-'*6}  {'-'*5}")
for etype, count in etype_counts.items():
    pct = 100 * count / len(df)
    print(f"  {etype:<35}  {count:>6,}  {pct:>5.1f}%")

# ---------------------------------------------------------------------------
# 6. Events per team
# ---------------------------------------------------------------------------
section("6. EVENTS PER TEAM")
team_counts = df["team"].value_counts()
print(f"  {'team':<20}  {'count':>6}  {'%':>5}")
print(f"  {'-'*20}  {'-'*6}  {'-'*5}")
for team, count in team_counts.items():
    pct = 100 * count / len(df)
    print(f"  {team:<20}  {count:>6,}  {pct:>5.1f}%")

# ---------------------------------------------------------------------------
# 7. Events per match and team
# ---------------------------------------------------------------------------
section("7. EVENTS PER MATCH AND TEAM")
cross = (
    df.groupby(["match_id", "team"])
    .size()
    .rename("events")
    .reset_index()
    .sort_values(["match_id", "events"], ascending=[True, False])
)
print(f"  {'match_id':<12}  {'team':<20}  {'events':>6}")
print(f"  {'-'*12}  {'-'*20}  {'-'*6}")
prev_match = None
for _, row in cross.iterrows():
    if prev_match is not None and row["match_id"] != prev_match:
        print()  # blank line between matches for readability
    print(f"  {str(row['match_id']):<12}  {row['team']:<20}  {row['events']:>6,}")
    prev_match = row["match_id"]

# ---------------------------------------------------------------------------
# 8. Missing-value percentage for every column
# ---------------------------------------------------------------------------
section("8. MISSING VALUES PER COLUMN")
print(f"  {'column':<20}  {'missing':>7}  {'%':>5}")
print(f"  {'-'*20}  {'-'*7}  {'-'*5}")
for col in df.columns:
    missing = df[col].isna().sum()
    pct     = 100 * missing / len(df)
    print(f"  {col:<20}  {missing:>7,}  {pct:>5.1f}%")

# ---------------------------------------------------------------------------
# 9. Counts for key event types
# ---------------------------------------------------------------------------
section("9. KEY EVENT TYPE COUNTS")

key_types = [
    "Pass",
    "Carry",
    "Shot",
    "Pressure",
    "Ball Receipt*",
    "Interception",
    "Duel",
    "Dribble",
    "Clearance",
    "Foul Committed",
    "Foul Won",
    "Goal Keeper",
    "Substitution",
    "Starting XI",
]

all_types = df["event_type"].value_counts()

print(f"  {'event_type':<20}  {'count':>6}  {'available':>10}")
print(f"  {'-'*20}  {'-'*6}  {'-'*10}")
for etype in key_types:
    count     = int(all_types.get(etype, 0))
    available = "YES" if count > 0 else "NO"
    print(f"  {etype:<20}  {count:>6,}  {available:>10}")

# ---------------------------------------------------------------------------
# Done
# ---------------------------------------------------------------------------
section("DONE")
print(f"  Source: {CSV_PATH}")
print()
