"""Investment Trend Predictor — standalone Flask app.

Live data, no API key, no database:
- All tickers (US equities / ETFs and crypto): Yahoo Finance chart API
  (https://query1.finance.yahoo.com) FIRST — Yahoo is on
  PythonAnywhere's free allowlist, so this is the primary source.
- Fallback: Stooq CSV (https://stooq.com/q/d/l/?s=<ticker>.us&i=d).
  Stooq is NOT on PythonAnywhere's free allowlist, so it is only a
  fallback for use off PythonAnywhere / if Yahoo fails.
- Results cached in memory for 30 minutes.
- requests picks up PythonAnywhere's http_proxy/https_proxy env vars
  automatically; no proxy is hardcoded here.
"""
import csv
import io
import json
import re
import time
from datetime import datetime, timezone

import requests
from flask import Flask, jsonify, render_template, request

from indicators import compute_indicators

app = Flask(__name__)
CACHE_TTL = 1800  # 30 minutes
_cache = {}  # ticker -> (fetched_at, bars)

UA = {"User-Agent": "Mozilla/5.0 (compatible; InvestmentTrendPredictor/1.0)"}
CRYPTO = {"BTC-USD", "ETH-USD", "BTCUSD", "ETHUSD", "SOL-USD", "XRP-USD", "DOGE-USD", "LTC-USD", "ADA-USD"}

def _parse_stooq(text):
    bars = []
    reader = csv.DictReader(io.StringIO(text))
    for row in reader:
        try:
            bars.append({
                "date": row["Date"],
                "open": float(row["Open"]), "high": float(row["High"]),
                "low": float(row["Low"]), "close": float(row["Close"]),
                "volume": int(float(row["Volume"])),
            })
        except (KeyError, TypeError, ValueError):
            continue
    return bars

def _fetch_stooq(symbol):
    url = f"https://stooq.com/q/d/l/?s={symbol}&i=d"
    r = requests.get(url, headers=UA, timeout=20)
    r.raise_for_status()
    bars = _parse_stooq(r.text)
    if len(bars) < 60:
        raise ValueError(f"Stooq returned only {len(bars)} bars for {symbol}")
    return bars

def _fetch_yahoo(ticker):
    url = (f"https://query1.finance.yahoo.com/v8/finance/chart/{ticker}"
           f"?range=5y&interval=1d&includePrePost=false")
    r = requests.get(url, headers=UA, timeout=20)
    r.raise_for_status()
    payload = r.json()
    chart = payload.get("chart", {})
    if chart.get("error"):
        raise ValueError(f"Yahoo error for {ticker}: {chart['error']}")
    results = chart.get("result") or []
    if not results:
        raise ValueError(f"Yahoo returned no data for {ticker}")
    data = results[0]
    ts = data["timestamp"]
    q = data["indicators"]["quote"][0]
    bars = []
    for i, t in enumerate(ts):
        if q["close"][i] is None:
            continue
        bars.append({
            "date": datetime.fromtimestamp(t, timezone.utc).strftime("%Y-%m-%d"),
            "open": float(q["open"][i] or q["close"][i]),
            "high": float(q["high"][i] or q["close"][i]),
            "low": float(q["low"][i] or q["close"][i]),
            "close": float(q["close"][i]),
            "volume": int(q["volume"][i] or 0),
        })
    if len(bars) < 60:
        raise ValueError(f"Yahoo returned only {len(bars)} bars for {ticker}")
    return bars

def _normalise(ticker):
    t = ticker.strip().upper()
    t = re.sub(r"[^A-Z0-9.\-]", "", t)
    return t

def _stooq_symbol(ticker):
    base = ticker.replace("-", "").replace(".", "")
    if ticker in CRYPTO or base in ("BTCUSD", "ETHUSD", "SOLUSD", "XRPUSD", "DOGEUSD", "LTCUSD", "ADAUSD"):
        return base.lower()  # e.g. btcusd
    if ticker.endswith(".US"):
        return ticker.lower()
    return f"{ticker.lower()}.us"

def fetch_bars(ticker):
    now = time.time()
    if ticker in _cache and now - _cache[ticker][0] < CACHE_TTL:
        return _cache[ticker][1], True
    errors = []
    # 1) Yahoo Finance chart API (no key) — primary.
    # Yahoo (.yahoo.com / query1.finance.yahoo.com) is on
    # PythonAnywhere's free allowlist; Stooq is not.
    try:
        bars = _fetch_yahoo(ticker)
    except Exception as e:  # noqa: BLE001 - fall through to Stooq
        errors.append(f"Yahoo: {e}")
        bars = None
    # 2) Stooq CSV — fallback only (not allowlisted on PythonAnywhere).
    if bars is None:
        try:
            bars = _fetch_stooq(_stooq_symbol(ticker))
        except Exception as e:  # noqa: BLE001
            errors.append(f"Stooq: {e}")
            raise ValueError("Could not fetch price history for "
                             f"{ticker} ({'; '.join(errors)}). "
                             "Check the ticker — US stocks/ETFs and major "
                             "crypto (BTC-USD, ETH-USD) are covered; "
                             "HKEX tickers such as 0700.HK are not.")
    bars = sorted(bars, key=lambda b: b["date"])[-600:]
    _cache[ticker] = (now, bars)
    return bars, False

def weekly_bars(daily):
    """Roll daily bars up into calendar-week bars."""
    weeks = {}
    for b in daily:
        dt = datetime.strptime(b["date"], "%Y-%m-%d")
        key = dt.isocalendar()[:2]  # (year, week)
        w = weeks.setdefault(key, {"date": b["date"], "open": b["open"],
                                   "high": b["high"], "low": b["low"],
                                   "close": b["close"], "volume": 0})
        w["high"] = max(w["high"], b["high"])
        w["low"] = min(w["low"], b["low"])
        w["close"] = b["close"]
        w["volume"] += b["volume"]
        w["date"] = b["date"]  # last day of the week
    return sorted(weeks.values(), key=lambda b: b["date"])

@app.route("/")
def index():
    return render_template("index.html")

@app.route("/health")
def health():
    return jsonify({"status": "ok"})

@app.route("/api/analyze")
def analyze():
    ticker = _normalise(request.args.get("ticker", "AAPL"))
    if not ticker:
        return jsonify({"error": "Provide a ticker, e.g. AAPL or BTC-USD"}), 400
    horizon = request.args.get("horizon", "short").lower()
    if horizon not in ("short", "long"):
        horizon = "short"
    try:
        daily, cached = fetch_bars(ticker)
    except ValueError as e:
        return jsonify({"error": str(e)}), 404
    bars = daily if horizon == "short" else weekly_bars(daily)
    if len(bars) < 60:
        return jsonify({"error": f"Not enough history for {ticker} ({len(bars)} bars)"}), 404
    indicators, score, verdict, chart = compute_indicators(bars)
    price = bars[-1]["close"]
    prev = bars[-2]["close"]
    return jsonify({
        "ticker": ticker,
        "horizon": horizon,
        "price": round(price, 2),
        "change": round(price - prev, 2),
        "change_pct": round(100 * (price / prev - 1), 2),
        "as_of": bars[-1]["date"],
        "bars": len(bars),
        "cached": cached,
        "score": score,
        "verdict": verdict,
        "bullish": sum(1 for i in indicators if i["vote"] > 0),
        "bearish": sum(1 for i in indicators if i["vote"] < 0),
        "neutral": sum(1 for i in indicators if i["vote"] == 0),
        "indicators": indicators,
        "chart": chart,
    })

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
