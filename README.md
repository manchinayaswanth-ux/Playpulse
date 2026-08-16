# PlayPulse

PlayPulse is a football analytics platform built for PeddieHacks 2026. It ingests StatsBomb Open Data match events, computes match-level and period-level metrics, identifies critical periods through anomaly and impact scoring, and presents the results through an interactive React dashboard.

## What Problem It Solves

Raw football event data is dense and difficult to interpret. PlayPulse transforms StatsBomb event streams into structured, understandable analytics — identifying the most decisive moments in a match and explaining why they mattered, all through transparent, deterministic calculations.

## How PlayPulse Works

1. **Ingest**: Raw StatsBomb JSON files are used locally for processing and are intentionally excluded from the Git repository.
2. **Process**: The backend normalizes events and produces processed data for analysis.
3. **Analyse**: The backend computes match metrics, period metrics, critical periods, and event evidence via modules in `backend/app/`.
4. **Visualise**: The React frontend consumes the FastAPI backend to render match analytics and insights.

## Key Features

### Dashboard
- **Match Selector** — Select from available matches and trigger full analysis
- **Match Overview** — Per-team stats: goals, shots, xG, passes, pass accuracy, pressures, interceptions, ball recoveries, clearances, counterpresses, carries
- **Match Insights** — Deterministic turning-point analysis, match style comparison, finishing vs xG evaluation, and supporting event evidence (no LLM used)
- **Performance Timeline** — xG and metrics broken down by 15-minute periods with Recharts bar chart
- **Critical Periods** — Periods ranked by final criticality (composite of anomaly score and impact score)
- **Event Evidence** — Goal, shot, and defensive event details for the top critical periods

### Additional Pages
- **Matches** — Grid of all available matches with direct analyse action
- **Teams** — Unique teams derived from available match data
- **About** — Project description, analytics pipeline, and technology stack

## Analytics Pipeline

1. **Match-level metrics** (`metrics.py`) are calculated from StatsBomb events — goals, shots, xG, passes, pressures, and other per-team statistics.
2. **Period metrics** (`period_metrics.py`) divide each match into 15-minute time buckets and compute metrics per period per team.
3. **Critical periods** (`critical_periods.py`, `criticality.py`) use the backend's existing criticality calculation — combining anomaly detection (z-score based momentum shifts) with impact scoring (goal threat) to produce a final criticality score for each period.
4. **Event evidence** (`event_evidence.py`) extracts the supporting events (goals, shots, interceptions, pressures, etc.) for the top critical periods.
5. **Match Insights** are generated deterministically in the frontend by comparing already-calculated backend values — no AI, LLM, or machine learning is used.

## Tech Stack

| Layer | Technology |
|-------|-----------|
| Frontend | React, Vite, Recharts |
| Backend | FastAPI, Python |
| Data Source | StatsBomb Open Data |
| Analytics | Python, pandas |

## Project Structure

```
PlayPulse/
├── backend/                # FastAPI backend and analytics pipeline
│   ├── app/
│   │   ├── main.py             # FastAPI application and routes
│   │   ├── metrics.py          # Match-level metrics
│   │   ├── period_metrics.py   # Period-level metrics
│   │   ├── critical_periods.py # Critical period detection
│   │   ├── criticality.py      # Criticality scoring
│   │   ├── event_evidence.py   # Event evidence extraction
│   │   └── data_processor.py   # Data ingestion and normalisation
│   └── requirements.txt
├── frontend/               # Vite + React frontend
│   ├── src/
│   │   ├── App.jsx
│   │   ├── api/                # API client layer
│   │   └── components/         # Page and section components
│   └── package.json
├── data/
│   ├── raw/        # Local StatsBomb data, not committed
│   └── processed/  # Local generated processing output
└── README.md
```

## How to Run Locally

### 1. Backend

```bash
cd backend
pip install -r requirements.txt
python -m uvicorn app.main:app --reload
```

The backend API will be available at: `http://127.0.0.1:8000`

API documentation (Swagger): `http://127.0.0.1:8000/docs`

### 2. Frontend

```bash
cd frontend
npm install
npm run dev
```

Vite will display the local development URL in the terminal.

## Available Matches

The following World Cup 2022 matches are currently available for analysis:

| Match ID | Teams |
|----------|-------|
| 3857255 | Japan vs Spain |
| 3869321 | Argentina vs Netherlands |
| 3869685 | Argentina vs France |

## Data Source

Raw event data comes from [StatsBomb Open Data](https://github.com/statsbomb/open-data). Raw StatsBomb JSON files are used locally for processing and are intentionally excluded from the Git repository. Respect StatsBomb's terms for any redistribution of raw data.

## Limitations

- Limited to the three verified matches listed above — not a comprehensive dataset.
- Event normalisation may not cover every edge-case event type present in StatsBomb data.
- The analytics pipeline is single-process and intended for small-to-medium datasets.
- No possession percentage metric is currently calculated.
- All insights are deterministic — no AI, LLM, or external prediction APIs are used.
