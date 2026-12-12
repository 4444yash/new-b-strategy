"""
Code snippet to integrate into your existing app.py
Copy the routes and helper functions below into app.py.
"""

from fastapi import Request, HTTPException
from fastapi.responses import HTMLResponse, JSONResponse
import os
import json
import sqlite3

BREAKOUT_JSON_PATH = os.path.join("data", "breakout_live_state.json")
HISTORICAL_JSON_PATH = os.path.join("data", "historical_cohort_data.json")

def load_breakout_data():
    """Loads current live breakout state and historical cohort data."""
    live_state = {
        'timestamp': 'N/A',
        'new_buy_signals': [],
        'active_holdings': [],
        'exit_alerts': [],
        'watchlist_candidates': []
    }
    if os.path.exists(BREAKOUT_JSON_PATH):
        try:
            with open(BREAKOUT_JSON_PATH, "r") as f:
                live_state = json.load(f)
        except Exception as e:
            print(f"Error reading live breakout JSON: {e}")
            
    historical_data = {
        'cohort_summary': [],
        'combined_summary': {},
        'historical_trades': []
    }
    if os.path.exists(HISTORICAL_JSON_PATH):
        try:
            with open(HISTORICAL_JSON_PATH, "r") as f:
                historical_data = json.load(f)
        except Exception as e:
            print(f"Error reading historical JSON: {e}")
            
    return live_state, historical_data

# ==========================================
# 1. Standalone Breakout Strategy Page Route
# ==========================================
@app.get("/breakouts", response_class=HTMLResponse)
async def get_breakout_strategy_page(request: Request):
    """
    Renders the dedicated IPO Breakout Strategy page with 4 tabs:
    - Active Trades & Watchlist Radar
    - Trade History (All 325 Trades)
    - Yearly Cohort Results & Expectancy
    - Strategy Blueprint & Mechanics
    """
    live_state, historical_data = load_breakout_data()
    return templates.TemplateResponse(
        "breakouts.html",
        {
            "request": request,
            "live_state": live_state,
            "historical_data": historical_data
        }
    )

# ==========================================
# 2. JSON API Endpoint (For dynamic updates)
# ==========================================
@app.get("/api/breakouts/data")
async def get_breakout_api_data():
    """Returns raw JSON of live breakout state and historical cohorts."""
    live_state, historical_data = load_breakout_data()
    return JSONResponse(content={
        "status": "success",
        "live": live_state,
        "historical": historical_data
    })

# ==========================================
# 3. Webhook Endpoint for GitHub Actions
# ==========================================
@app.post("/api/breakouts/update")
async def update_breakout_state(payload: dict):
    """
    Receives latest scan results from GitHub Actions cron
    and persists them into data/breakout_live_state.json.
    """
    try:
        os.makedirs("data", exist_ok=True)
        with open(BREAKOUT_JSON_PATH, "w") as f:
            json.dump(payload, f, indent=2)
        return {"status": "success", "message": "Breakout state updated successfully."}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

