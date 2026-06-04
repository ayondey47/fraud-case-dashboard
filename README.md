# Fraud Case Dashboard (Web)

A Flask web application for managing fraud investigation cases — full case lifecycle from Open through Investigation to Closed, with analyst notes, status history, and a real-time dashboard.

## Features

- **Case Management** — open, investigate, escalate, close cases with full audit trail
- **Dashboard** — KPI cards, status breakdown, top fraud types, recent cases
- **Investigation Notes** — timestamped notes per analyst per case
- **Status History** — complete change log (who changed what, when)
- **Search & Filter** — by status, priority, fraud type, or free text
- **Case Detail** — all evidence, notes, history in one view
- **REST API** — `/api/stats` returns JSON summary

## Fraud Types Supported

Account Takeover, Identity Theft, Payment Fraud, Money Laundering, Check Fraud, Wire Fraud, Card Fraud, Phishing, Insider Threat

## Quick Start

```bash
pip install -r requirements.txt
python app.py
```

Open `http://localhost:5000` — 12 sample cases auto-load covering all fraud types and statuses.

## Tech Stack

- Python 3.10+, Flask, SQLite, Bootstrap 5, Bootstrap Icons

## Tests

```bash
python -m pytest tests/ -v
```

32 tests across database operations and Flask routes.
