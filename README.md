# Kooltrip

An AI agent that organizes business trips around the meetings, and repairs the whole trip when something changes. All travel data is simulated.

## Run it

Double-click `start.bat`, or:

```
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python -m uvicorn app.main:app --port 8000
```

Then open http://localhost:8000. Copy `.env.example` to `.env` and add a Gemini key.

## Test it

```
.venv\Scripts\python -m pip install -r requirements-dev.txt
.venv\Scripts\python -m pytest
```

## API

| Route | Purpose | State |
|---|---|---|
| `GET /api/health` | Server status | Ready |
| `GET /api/demo` | Traveller, meetings, calendar notes | Ready |
| `POST /api/trips` | Save a request | Ready |
| `GET /api/trips/{id}` | Trip and action log | Ready |
| `DELETE /api/trips/{id}` | Delete a trip and its log | Ready |
| `POST /api/trips/{id}/plan` | Agent proposes plans, steps shown live | Ready |
| `POST /api/trips/{id}/approve` | A person approves a plan | Ready |
| `POST /api/trips/{id}/disrupt` | Simulate the flight delay and show what it breaks | Ready |
| `POST /api/trips/{id}/repair` | Agent proposes one repair, steps shown live | Ready |
| `POST /api/trips/{id}/approve-repair` | A person approves the repair and the messages | Ready |
