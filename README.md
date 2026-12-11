# Investment Trend Predictor — standalone, for Render (free tier) and PythonAnywhere (free, no card)

A live, searchable investment app. Type any US stock / ETF ticker
(AAPL, MSFT, NVDA, TSLA, SPY, QQQ) or major crypto (BTC-USD, ETH-USD)
and it fetches real daily price history at request time, computes
**exactly 30 technical indicators**, and combines them into a
consensus score from −100 to +100:

- **≥ +50** Strong Up · **≥ +20** Up · **> −20** Neutral · **≥ −50** Down · **< −50** Strong Down

Short-term uses daily bars (days-to-weeks outlook); long-term rolls
daily bars into weekly bars (months-ahead outlook). The chart shows
price with SMA 20 / SMA 50 overlays and volume.

> **Disclaimer:** technical signals only, not financial advice.
> They do not guarantee what a price will do.

## How the data works

- **All tickers (US equities / ETFs and crypto):** Yahoo Finance
  chart API (`query1.finance.yahoo.com/v8/finance/chart/<ticker>`)
  **first** — free, no API key. Yahoo (`.yahoo.com`) is on
  PythonAnywhere's free allowlist, so Yahoo-first is what makes the
  app work on PythonAnywhere.
- **Fallback only:** Stooq CSV (`stooq.com/q/d/l/?s=<ticker>.us&i=d`).
  Stooq is **not** on PythonAnywhere's free allowlist, so it is only
  used if Yahoo fails (e.g. when running off PythonAnywhere).
- Results are cached in memory for **30 minutes**.
- No database, no secrets, no paid API key.
- `requests` picks up PythonAnywhere's `http_proxy` / `https_proxy`
  environment variables automatically; no proxy is hardcoded.

**Coverage limits:** US stocks, ETFs and major crypto only.
HKEX tickers such as `0700.HK` are **not** covered, and neither are
most non-US exchanges.

## Files

| File | What it is |
|---|---|
| `app.py` | Flask app: `/`, `/health`, `/api/analyze?ticker=AAPL&horizon=short\|long` |
| `indicators.py` | Exactly 30 indicators (pure Python), consensus score, chart data |
| `templates/index.html` | Frontend page |
| `static/app.js`, `static/style.css` | Frontend logic (canvas chart) and styling |
| `investment_trend_predictor_wsgi.py` | PythonAnywhere WSGI file — copy its contents into the WSGI file PythonAnywhere shows on the Web tab; it exposes the Flask app as `application` |
| `requirements.txt` | Pinned dependencies (Flask, gunicorn, requests) |
| `Procfile` | Render start command |
| `render.yaml` | Render blueprint: free web service |
| `README.md` | This file |

## Run locally

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python app.py
# open http://127.0.0.1:5000
# curl http://127.0.0.1:5000/health
# curl "http://127.0.0.1:5000/api/analyze?ticker=AAPL&horizon=short"
```

## Deploy to PythonAnywhere (free Beginner account — no card)

This is the no-card option. PythonAnywhere's free **Beginner**
account gives you 1 web app at `<your-username>.pythonanywhere.com`,
free forever, with no card needed.

Limits to know first:
- **Must renew monthly:** the free web app expires after about a
  month unless you log in and click "Run until 3 months from now"
  (the Web tab shows the expiry date and a renew button).
- **100 CPU-seconds per day** on the free plan (the web app itself
  is light; the 30-minute cache helps).
- **Outbound internet only to allowlisted sites** on the free plan.
  Yahoo Finance (`.yahoo.com`) **is** allowlisted; Stooq is **not**.
  That is why this app tries Yahoo first for every ticker — if it
  tried Stooq first, every request would fail on PythonAnywhere.
- No database, no secrets, no paid API key.

Steps:
1. **Put the code on GitHub.** This repo is already there:
   `https://github.com/hingorforever-ux/investment-trend-predictor`
   (branch `main`).
2. **Create a free PythonAnywhere account** at
   pythonanywhere.com — sign up for the Beginner (free) account.
   No card is needed.
3. **Get the code onto PythonAnywhere.** Open a Bash console
   (Dashboard → Consoles → Bash) and run:
   ```bash
   cd ~
   git clone https://github.com/hingorforever-ux/investment-trend-predictor.git
   cd investment-trend-predictor
   ```
   (Or upload the files with the Files tab instead.)
4. **Create a virtualenv and install dependencies.** In the same
   Bash console:
   ```bash
   mkvirtualenv --python=/usr/bin/python3.12 investment-trend-predictor
   pip install -r requirements.txt
   ```
   If `python3.12` is not available, use the Python version you
   pick in step 5 instead (e.g. `/usr/bin/python3.11`).
   Alternatively, create the virtualenv from the Web tab — see step 5.
5. **Add a new web app.** Web tab → **Add a new web app** →
   choose your domain (`<your-username>.pythonanywhere.com`) →
   **Flask** → pick the same Python version as in step 4 (e.g.
   Python 3.12) → when it asks for the path to your Flask app,
   enter `/home/<your-username>/investment-trend-predictor/app.py`
   (replace `<your-username>` with your PythonAnywhere username).
6. **Point the virtualenv at your app.** On the Web tab, under
   "Virtualenv", enter:
   `/home/<your-username>/.virtualenvs/investment-trend-predictor`
7. **Set the WSGI file.** On the Web tab, click the "WSGI
   configuration file" link (normally
   `/var/www/<your-username>_pythonanywhere_com_wsgi.py`).
   Replace its contents with the contents of
   `investment_trend_predictor_wsgi.py` from this repo, editing
   `PROJECT_DIR` to `/home/<your-username>/investment-trend-predictor`
   (the file also auto-detects its own folder if you copy it into
   the project folder). It must expose the Flask app as
   `application` — that file does: `from app import app as application`.
8. **Reload.** Click the green **Reload** button at the top of the
   Web tab, then open `https://<your-username>.pythonanywhere.com`.
   Search a ticker (e.g. AAPL) — it should return a live analysis.
   Share that link with your friend; anyone with it can search
   tickers and see the same live analysis. Nothing they type is saved.
9. **Renew monthly.** When the Web tab says the app is about to
   expire, click the renew / "Run until 3 months from now" button.

If a ticker returns an error, it is usually Yahoo rate-limiting or
being slow — wait a minute and try again; the app returns a clear
error instead of inventing data.

## Deploy to Render (free tier) — step by step

> Note (Dec 2026): Render's free plan now asks for a card on file
> before it will deploy a service, even though it says there are no
> charges while on the free plan. If you do not have a card, use
> PythonAnywhere above instead. The Render instructions below are
> kept for reference.

1. **Put the code on GitHub.** Create a new repository on GitHub
   (free account), then upload / push all the files in this folder
   (`app.py`, `indicators.py`, `templates/`, `static/`,
   `requirements.txt`, `Procfile`, `render.yaml`, `README.md`).
   You can do this in the browser: GitHub → New repository →
   “uploading an existing file”.
2. **Create a Render account** at render.com (free — sign up with
   GitHub or email). No card is needed for the free plan.
3. **New Web Service:** Dashboard → **New +** → **Web Service** →
   choose **“Build and deploy from a Git repository”** and pick your
   new repo. (Alternatively, Render can detect the `render.yaml`
   blueprint if you choose “New Blueprint Instance”.)
4. **Settings** (Render usually fills these in from `render.yaml` /
   `Procfile` — check they match):
   - Name: `investment-trend-predictor`
   - Environment: **Python**
   - Build command: `pip install -r requirements.txt`
   - Start command: `gunicorn app:app --bind 0.0.0.0:$PORT --workers 1 --threads 4 --timeout 60`
   - Instance type / Plan: **Free**
5. **Create Web Service** and wait for the first deploy (a few minutes).
6. **Open your URL** — Render gives you one like
   `https://investment-trend-predictor.onrender.com`. Share that link
   with your friend; anyone with it can search tickers and see the
   same live analysis. Nothing they type is saved.

## Free-tier behaviour to expect

- **Sleep:** the free service spins down after ~15 minutes with no
  traffic. The first visit after that takes **about 1 minute** to
  wake up — the page will look like it is loading, then it works.
  Later visits while it is awake are fast.
- **Limits:** 750 instance hours a month on the free plan; no
  database is used, so the 30-day free-Postgres expiry does not apply.
- **Data:** Yahoo Finance / Stooq are free public endpoints. They
  can occasionally be slow or rate-limited; the app then returns a
  clear error instead of inventing data. Refreshing after a minute
  usually works. On PythonAnywhere free, Yahoo is allowlisted and
  is tried first; Stooq is not allowlisted, so it is fallback-only.

## The 30 indicators

SMA 20 trend, SMA 50 trend, SMA 200 trend, SMA 20/50 cross,
SMA 50/200 cross, EMA 20 trend, EMA 50 trend, EMA 12/26 cross,
MACD line vs signal, MACD histogram, RSI (14), Stochastic %K,
CCI (20), Williams %R (14), ROC (14), Ultimate Oscillator,
Awesome Oscillator, ADX trend strength, Bollinger %B,
Donchian Channel (20), Ichimoku Cloud, Supertrend, Parabolic SAR,
Aroon Up/Down, VWAP, OBV trend, Chaikin Money Flow (20),
Money Flow Index (14), Force Index (13), ATR (14) — volatility
(ATR is shown for context and is neutral; it does not vote, so the
score is the sum of the other 29 votes scaled to −100…+100).
