# Migration Guide: Integrating the IPO Breakout Strategy Engine

This guide provides step-by-step instructions to integrate the **IPO Friday Close Breakout Strategy** into your existing FastAPI & GitHub Actions project.

---

## 📦 What's in the Migration Package

| File | Destination in Your Project | Purpose |
| :--- | :--- | :--- |
| `ipo_breakout_scanner.py` | `./ipo_breakout_scanner.py` | Daily scanner that computes Friday closes, tracks breakouts, and triggers push alerts. |
| `templates/breakouts.html` | `./templates/breakouts.html` | A dedicated page with 4 tabs (Open Trades & Radar, Trade History, Cohort Results, Strategy Blueprint). |
| `data/historical_cohort_data.json` | `./data/historical_cohort_data.json` | Complete dataset of all 325 historical trades & 10 cohorts (2018–2026) for instant dashboard rendering. |
| `app_routes_snippet.py` | Reference for `./app.py` | FastAPI route handlers to paste into your `app.py`. |

---

## 🛠️ Step 1: Copy Files into Your Repository

1. Copy `ipo_breakout_scanner.py` into the root directory of your project.
2. Copy `templates/breakouts.html` into your existing `templates/` folder.
3. Copy `data/historical_cohort_data.json` into your existing `data/` folder.

---

## 🔌 Step 2: Add Routes to `app.py`

Open your `app.py` and add the following snippet:

```python
import os
import json
from fastapi import Request, HTTPException
from fastapi.responses import HTMLResponse, JSONResponse

BREAKOUT_JSON_PATH = os.path.join("data", "breakout_live_state.json")
HISTORICAL_JSON_PATH = os.path.join("data", "historical_cohort_data.json")

def load_breakout_data():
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
        except Exception:
            pass
            
    historical_data = {
        'cohort_summary': [],
        'combined_summary': {},
        'historical_trades': []
    }
    if os.path.exists(HISTORICAL_JSON_PATH):
        try:
            with open(HISTORICAL_JSON_PATH, "r") as f:
                historical_data = json.load(f)
        except Exception:
            pass
            
    return live_state, historical_data

# Dedicated Breakout Strategy Page Route
@app.get("/breakouts", response_class=HTMLResponse)
async def get_breakout_page(request: Request):
    live_state, historical_data = load_breakout_data()
    return templates.TemplateResponse(
        "breakouts.html",
        {
            "request": request,
            "live_state": live_state,
            "historical_data": historical_data
        }
    )

# Webhook Endpoint for GitHub Actions Cron Updates
@app.post("/api/breakouts/update")
async def update_breakout_state(payload: dict):
    try:
        os.makedirs("data", exist_ok=True)
        with open(BREAKOUT_JSON_PATH, "w") as f:
            json.dump(payload, f, indent=2)
        return {"status": "success", "message": "State updated"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
```

---

## 🔗 Step 3: Add a Navigation Link in `templates/index.html`

In your existing `templates/index.html`, add a button or navbar link to let users navigate to the breakout page:

```html
<a href="/breakouts" class="inline-flex items-center space-x-1.5 px-3 py-1.5 bg-sky-500/10 hover:bg-sky-500/20 text-sky-400 rounded-lg text-xs font-semibold transition-colors border border-sky-500/30">
  <span>⚡ Breakout Engine</span>
</a>
```

---

## ⚙️ Step 4: Add Scanner to `run_pipeline.py`

Open `run_pipeline.py` and import or call `ipo_breakout_scanner.py` at the end of the pipeline sequence:

```python
# In run_pipeline.py:
from ipo_breakout_scanner import run_breakout_scan

def main():
    # ... your existing scraping and prediction pipeline ...
    
    # Run the Friday Close Breakout Scanner
    print("\nRunning IPO Breakout Scanner...")
    run_breakout_scan()

if __name__ == "__main__":
    main()
```

---

## ⏰ Step 5: Configure the GitHub Actions Schedule

In your `.github/workflows/run_pipeline.yml`, ensure the cron runs around **3:45 PM IST (10:15 UTC)** Monday through Friday so it captures the official 3:30 PM closing prices:

```yaml
on:
  schedule:
    # 10:15 UTC is 3:45 PM IST (Monday - Friday)
    - cron: '15 10 * * 1-5'
  workflow_dispatch: # Allows manual trigger from GitHub UI
```

Ensure the following environment variables are set in your GitHub repository Secrets:
* `API_URL`: Your live Railway URL (e.g. `https://your-app.up.railway.app`)
* `NTFY_TOPIC`: Your ntfy topic name (e.g. `my_ipo_alerts`) for phone notifications.

---

## 🧪 Step 6: Test Locally

1. Install dependencies (if not already present):
   ```bash
   pip install yfinance requests
   ```
2. Run the scanner script locally:
   ```bash
   python ipo_breakout_scanner.py
   ```
3. Start your FastAPI server:
   ```bash
   python -m uvicorn app:app --port 8000 --reload
   ```
4. Open [http://localhost:8000/breakouts](http://localhost:8000/breakouts) in your browser.
   * Tab 1: View active trades, buy signals, and the watchlist radar.
   * Tab 2: Search and filter all 325 historical trades.
   * Tab 3: Inspect the 10-cohort expectancy and capital utilization.
   * Tab 4: Review the complete strategy specification.

---

## 🚀 Step 7: Push & Deploy

Commit and push your changes to GitHub:
```bash
git add .
git commit -m "feat: add dedicated IPO Breakout Strategy engine page and daily scanner"
git push origin main
```
* Railway will automatically rebuild and deploy the new `/breakouts` route.
* GitHub Actions will run the scanner daily at 3:45 PM IST, send push alerts to your phone, and refresh the dashboard.

