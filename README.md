# Investment Trend Predictor — standalone, for Render (free tier)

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

- **US equities / ETFs:** Stooq CSV (`stooq.com/q/d/l/?s=<ticker>.us&i=d`) — free, no API key.
- **Crypto:** Stooq (`btcusd`, `ethusd`, …) first, then the Yahoo Finance
  chart API as a fallback — also free, no API key.
- Results are cached in memory for **30 minutes**.
- No database, no secrets, no paid API key.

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

## Deploy to Render (free tier) — step by step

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
- **Data:** Stooq / Yahoo Finance are free public endpoints. They
  can occasionally be slow or rate-limited; the app then returns a
  clear error instead of inventing data. Refreshing after a minute
  usually works.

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
