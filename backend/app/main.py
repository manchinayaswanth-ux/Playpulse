"""
main.py
-------
Step 14 — PlayPulse FastAPI backend.

Exposes the verified, already-built analytics pipeline through a small
REST API. This file does NOT recalculate or duplicate any analytics
logic — it only imports the existing functions from metrics.py,
period_metrics.py, critical_periods.py, criticality.py, and
event_evidence.py, and serializes their DataFrame output as JSON.

Pipeline reused (all unmodified):

    StatsBomb raw JSON
          |
    metrics.py               -> match-level team metrics
    period_metrics.py        -> time-period team metrics
    critical_periods.py      -> anomaly (z-score) scoring
    criticality.py           -> impact + final_criticality
    event_evidence.py        -> raw-event evidence for critical periods
          |
    main.py (THIS FILE)      -> REST API

Run from the backend/ directory:

    python -m uvicorn app.main:app --reload

API   : http://127.0.0.1:8000
Docs  : http://127.0.0.1:8000/docs

Uses only: FastAPI, Uvicorn, pandas, and the existing PlayPulse modules.
"""

import json
import pathlib
import sys

import pandas as pd
from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware

# Same import pattern used by critical_periods.py / criticality.py /
# event_evidence.py: make this file's own directory importable so the
# existing analytics modules can be imported by plain module name,
# regardless of how this app is launched (uvicorn, pytest, etc.).
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

import metrics                # noqa: E402  (Step 9)
import period_metrics         # noqa: E402  (Step 12A)
import critical_periods       # noqa: E402  (Step 12B)
import criticality            # noqa: E402  (Step 12C)
import event_evidence         # noqa: E402  (Step 13)


# ---------------------------------------------------------------------------
# FastAPI app + CORS
# ---------------------------------------------------------------------------
app = FastAPI(
    title="PlayPulse API",
    description="Football match intelligence API built on verified StatsBomb analytics.",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "http://localhost:5173",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ---------------------------------------------------------------------------
# Analytics computed ONCE at startup and cached in memory.
#
# The dataset is small and static (3 matches, raw JSON files that never
# change), so there is no need to recalculate the full pipeline on every
# request. Every endpoint below reads from these cached DataFrames.
# No Redis / database / task queue — just plain in-process caching, per
# the Step 14 spec for this hackathon prototype.
# ---------------------------------------------------------------------------
_MATCH_METRICS_DF = metrics.calculate_all_metrics()                                   # Step 9
_PERIOD_METRICS_DF = period_metrics.calculate_all_period_metrics()                     # Step 12A
_CRITICAL_SCORES_DF = critical_periods.calculate_critical_scores(_PERIOD_METRICS_DF)   # Step 12B
_CRITICALITY_DF = criticality.calculate_criticality(_CRITICAL_SCORES_DF)               # Step 12C


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
def _df_to_records(df: pd.DataFrame) -> list:
    """
    Convert a DataFrame into a list of plain, JSON-safe Python dicts.

    Round-tripping through DataFrame.to_json() / json.loads() converts
    numpy int64/float64 (and NaN) into native Python int / float / None,
    so FastAPI's JSON encoder never has to deal with numpy scalar types,
    and pandas DataFrames are never returned directly from an endpoint.
    """
    return json.loads(df.to_json(orient="records"))


def _known_match_ids() -> set:
    return set(_MATCH_METRICS_DF["match_id"].astype(str).unique())


def _require_known_match(match_id: str) -> None:
    """Raise HTTP 404 if match_id is not one of the loaded matches."""
    if match_id not in _known_match_ids():
        raise HTTPException(status_code=404, detail=f"Match {match_id} not found")


def _match_rows(df: pd.DataFrame, match_id: str) -> pd.DataFrame:
    return df[df["match_id"].astype(str) == match_id]


# ---------------------------------------------------------------------------
# 1. GET / — health check
# ---------------------------------------------------------------------------
@app.get("/")
def read_root():
    return {"name": "PlayPulse API", "status": "running"}


# ---------------------------------------------------------------------------
# 2. GET /api/matches — list available matches
# ---------------------------------------------------------------------------
@app.get("/api/matches")
def list_matches():
    matches = []
    for match_id in sorted(_known_match_ids()):
        teams = sorted(_match_rows(_MATCH_METRICS_DF, match_id)["team"].unique().tolist())
        matches.append({"match_id": match_id, "teams": teams})
    return {"matches": matches}


# ---------------------------------------------------------------------------
# 3. GET /api/matches/{match_id} — match-level team metrics (Step 9)
# ---------------------------------------------------------------------------
@app.get("/api/matches/{match_id}")
def get_match(match_id: str):
    _require_known_match(match_id)
    match_df = _match_rows(_MATCH_METRICS_DF, match_id).drop(columns=["match_id"])
    return {"match_id": match_id, "teams": _df_to_records(match_df)}


# ---------------------------------------------------------------------------
# 4. GET /api/matches/{match_id}/periods — time-period metrics (Step 12A)
# ---------------------------------------------------------------------------
@app.get("/api/matches/{match_id}/periods")
def get_match_periods(match_id: str):
    _require_known_match(match_id)
    period_df = _match_rows(_PERIOD_METRICS_DF, match_id)
    return {"match_id": match_id, "periods": _df_to_records(period_df)}


# ---------------------------------------------------------------------------
# 5. GET /api/matches/{match_id}/critical-periods — anomaly + impact (12B/12C)
# ---------------------------------------------------------------------------
CRITICAL_PERIOD_COLUMNS = [
    "match_id", "team", "period_number", "period_label",
    "goals", "shots", "total_xg",
    "anomaly_score", "impact_score", "final_criticality",
    "impact_category", "criticality_type",
]


@app.get("/api/matches/{match_id}/critical-periods")
def get_critical_periods(match_id: str):
    _require_known_match(match_id)
    match_df = _match_rows(_CRITICALITY_DF, match_id)[CRITICAL_PERIOD_COLUMNS]
    match_df = match_df.sort_values("final_criticality", ascending=False)
    return {"match_id": match_id, "critical_periods": _df_to_records(match_df)}


# ---------------------------------------------------------------------------
# 6. GET /api/matches/{match_id}/evidence — raw-event evidence (Step 13)
# ---------------------------------------------------------------------------
EVIDENCE_EVENT_COLUMNS = ["event_type", "minute", "player", "xg", "outcome", "description"]


@app.get("/api/matches/{match_id}/evidence")
def get_match_evidence(
    match_id: str,
    top_n: int = Query(5, ge=1, le=50, description="Number of most-critical periods (within this match) to fetch evidence for."),
):
    _require_known_match(match_id)

    match_criticality_df = _match_rows(_CRITICALITY_DF, match_id)
    top_periods, evidence_df = event_evidence.generate_evidence_for_top_periods(
        match_criticality_df, top_n=top_n
    )
    top_periods = top_periods.sort_values("final_criticality", ascending=False)

    periods_out = []
    for period_record in _df_to_records(top_periods[["team", "period_label"]]):
        period_events = evidence_df[
            (evidence_df["team"] == period_record["team"]) &
            (evidence_df["period_label"] == period_record["period_label"])
        ][EVIDENCE_EVENT_COLUMNS]
        periods_out.append({
            "team": period_record["team"],
            "period_label": period_record["period_label"],
            "events": _df_to_records(period_events),
        })

    return {"match_id": match_id, "periods": periods_out}


# ---------------------------------------------------------------------------
# 7. GET /api/matches/{match_id}/critical-summary — convenience endpoint
# ---------------------------------------------------------------------------
CRITICAL_SUMMARY_PERIOD_COLUMNS = [
    "team", "period_label", "final_criticality", "anomaly_score", "impact_score",
    "goals", "shots", "total_xg", "impact_category", "criticality_type",
]
SUMMARY_EVIDENCE_COLUMNS = ["minute", "event_type", "player", "description"]


@app.get("/api/matches/{match_id}/critical-summary")
def get_critical_summary(
    match_id: str,
    top_n: int = Query(5, ge=1, le=50, description="Number of most-critical periods to include, each with its evidence."),
):
    _require_known_match(match_id)

    # Match-level team metrics (Step 9)
    match_metrics_df = _match_rows(_MATCH_METRICS_DF, match_id).drop(columns=["match_id"])
    teams = _df_to_records(match_metrics_df)

    # Top critical periods (Step 12C) + their evidence (Step 13)
    match_criticality_df = _match_rows(_CRITICALITY_DF, match_id)
    top_periods, evidence_df = event_evidence.generate_evidence_for_top_periods(
        match_criticality_df, top_n=top_n
    )
    top_periods = top_periods.sort_values("final_criticality", ascending=False)

    critical_periods_out = _df_to_records(top_periods[CRITICAL_SUMMARY_PERIOD_COLUMNS])
    for period_record in critical_periods_out:
        period_events = evidence_df[
            (evidence_df["team"] == period_record["team"]) &
            (evidence_df["period_label"] == period_record["period_label"])
        ][SUMMARY_EVIDENCE_COLUMNS]
        period_record["evidence"] = _df_to_records(period_events)

    return {
        "match_id": match_id,
        "teams": teams,
        "critical_periods": critical_periods_out,
    }