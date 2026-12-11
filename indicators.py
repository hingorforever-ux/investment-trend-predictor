"""Exactly 30 technical indicators, pure Python (no pandas/numpy).

Each indicator returns {"name", "value", "vote", "explanation"} where
vote is +1 (bullish), -1 (bearish) or 0 (neutral).
Consensus score = sum(votes) / 30 * 100, in [-100, +100].
"""
import math

def sma(vals, n):
    out = [None]*len(vals)
    s = 0.0
    for i, v in enumerate(vals):
        s += v
        if i >= n:
            s -= vals[i-n]
        if i >= n-1:
            out[i] = s/n
    return out

def ema(vals, n):
    out = [None]*len(vals)
    k = 2/(n+1)
    prev = None
    for i, v in enumerate(vals):
        if i < n-1:
            continue
        if prev is None:
            prev = sum(vals[i-n+1:i+1])/n
            out[i] = prev
        else:
            prev = v*k + prev*(1-k)
            out[i] = prev
    return out

def _last(series):
    for v in reversed(series):
        if v is not None:
            return v
    return None

def _prev(series):
    seen = []
    for v in reversed(series):
        if v is not None:
            seen.append(v)
            if len(seen) == 2:
                return seen[1]
    return None

def rsi(closes, n=14):
    out = [None]*len(closes)
    gains, losses = [], []
    avg_g = avg_l = None
    for i in range(1, len(closes)):
        ch = closes[i]-closes[i-1]
        g, l = max(ch, 0.0), max(-ch, 0.0)
        gains.append(g); losses.append(l)
        if i < n:
            continue
        if avg_g is None:
            avg_g = sum(gains[:n])/n; avg_l = sum(losses[:n])/n
        else:
            avg_g = (avg_g*(n-1)+g)/n; avg_l = (avg_l*(n-1)+l)/n
        if avg_l == 0:
            out[i] = 100.0
        else:
            rs = avg_g/avg_l
            out[i] = 100 - 100/(1+rs)
    return out

def macd(closes):
    e12 = ema(closes, 12); e26 = ema(closes, 26)
    line = [None if a is None or b is None else a-b for a, b in zip(e12, e26)]
    vals = [v for v in line if v is not None]
    sig = ema(vals, 9)
    signal = [None]*(len(line)-len(vals)) + sig
    hist = [None if a is None or b is None else a-b for a, b in zip(line, signal)]
    return line, signal, hist

def atr(highs, lows, closes, n=14):
    trs = []
    for i in range(len(closes)):
        if i == 0:
            trs.append(highs[i]-lows[i])
        else:
            trs.append(max(highs[i]-lows[i], abs(highs[i]-closes[i-1]), abs(lows[i]-closes[i-1])))
    return sma(trs, n)

def compute_indicators(bars):
    """bars: list of dicts {date, open, high, low, close, volume}, oldest first.
    Returns (indicators list of exactly 30, chart dict)."""
    closes = [b["close"] for b in bars]
    highs = [b["high"] for b in bars]
    lows = [b["low"] for b in bars]
    vols = [b["volume"] for b in bars]
    n = len(closes)
    price = closes[-1]
    prev_close = closes[-2] if n > 1 else price

    s20, s50, s200 = sma(closes, 20), sma(closes, 50), sma(closes, 200)
    e12, e20, e26, e50 = ema(closes, 12), ema(closes, 20), ema(closes, 26), ema(closes, 50)
    rsi14 = rsi(closes, 14)
    mline, msig, mhist = macd(closes)
    atr14 = atr(highs, lows, closes, 14)

    # Stochastic %K / %D
    stoch_k = [None]*n
    for i in range(13, n):
        lo, hi = min(lows[i-13:i+1]), max(highs[i-13:i+1])
        stoch_k[i] = 100*(closes[i]-lo)/(hi-lo) if hi != lo else 50.0
    stoch_d = sma([v if v is not None else 50.0 for v in stoch_k], 3)

    # CCI
    cci = [None]*n
    for i in range(19, n):
        tp = [(highs[j]+lows[j]+closes[j])/3 for j in range(i-19, i+1)]
        m = sum(tp)/20
        md = sum(abs(x-m) for x in tp)/20
        cci[i] = (tp[-1]-m)/(0.015*md) if md else 0.0

    # Williams %R
    willr = [None]*n
    for i in range(13, n):
        lo, hi = min(lows[i-13:i+1]), max(highs[i-13:i+1])
        willr[i] = -100*(hi-closes[i])/(hi-lo) if hi != lo else -50.0

    # ROC
    roc = [None]*n
    for i in range(14, n):
        roc[i] = 100*(closes[i]/closes[i-14]-1) if closes[i-14] else 0.0

    # Ultimate Oscillator (7/14/28)
    def _bp(i):
        return closes[i] - min(lows[i], closes[i-1] if i else lows[i])
    def _tr(i):
        if i == 0:
            return highs[i]-lows[i]
        return max(highs[i], closes[i-1]) - min(lows[i], closes[i-1])
    uo = [None]*n
    for i in range(28, n):
        def avg(p):
            return sum(_bp(j) for j in range(i-p+1, i+1)) / sum(_tr(j) for j in range(i-p+1, i+1))
        uo[i] = 100*(4*avg(7)+2*avg(14)+avg(28))/7

    # Awesome Oscillator: SMA5 - SMA34 of median price
    med = [(h+l)/2 for h, l in zip(highs, lows)]
    ao = [None if a is None or b is None else a-b for a, b in zip(sma(med, 5), sma(med, 34))]

    # ADX / DI
    dm_p, dm_m = [0.0]*n, [0.0]*n
    for i in range(1, n):
        up, dn = highs[i]-highs[i-1], lows[i-1]-lows[i]
        dm_p[i] = up if up > dn and up > 0 else 0.0
        dm_m[i] = dn if dn > up and dn > 0 else 0.0
    tr14 = atr(highs, lows, closes, 14)
    dip = [None]*n; dim = [None]*n; adx = [None]*n
    # Wilder smoothing for DI
    sp = sm = st = None
    for i in range(1, n):
        tr = max(highs[i]-lows[i], abs(highs[i]-closes[i-1]), abs(lows[i]-closes[i-1]))
        if i < 14:
            continue
        if sp is None:
            sp = sum(dm_p[1:15]); sm = sum(dm_m[1:15]); st = sum(
                max(highs[j]-lows[j], abs(highs[j]-closes[j-1]), abs(lows[j]-closes[j-1])) for j in range(1, 15))
        else:
            sp = sp - sp/14 + dm_p[i]; sm = sm - sm/14 + dm_m[i]; st = st - st/14 + tr
        dip[i] = 100*sp/st if st else 0.0; dim[i] = 100*sm/st if st else 0.0
    dx = [None if a is None or b is None or (a+b) == 0 else 100*abs(a-b)/(a+b) for a, b in zip(dip, dim)]
    adx_vals = sma([v if v is not None else 0.0 for v in dx], 14)
    adx = adx_vals

    # Bollinger
    bb_mid = s20
    bb_up, bb_dn, pctb = [None]*n, [None]*n, [None]*n
    for i in range(19, n):
        w = closes[i-19:i+1]; m = sum(w)/20
        sd = math.sqrt(sum((x-m)**2 for x in w)/20)
        bb_up[i] = m+2*sd; bb_dn[i] = m-2*sd
        pctb[i] = (closes[i]-bb_dn[i])/(bb_up[i]-bb_dn[i]) if bb_up[i] != bb_dn[i] else 0.5

    # Donchian (20)
    don_up, don_dn = [None]*n, [None]*n
    for i in range(19, n):
        don_up[i] = max(highs[i-19:i+1]); don_dn[i] = min(lows[i-19:i+1])

    # Ichimoku: Tenkan 9, Kijun 26, Senkou B 52; cloud = (Senkou A+B)/2 shifted 26
    def _mid(a, b, period):
        out = [None]*n
        for i in range(period-1, n):
            out[i] = (max(a[i-period+1:i+1]) + min(b[i-period+1:i+1]))/2
        return out
    tenkan = _mid(highs, lows, 9); kijun = _mid(highs, lows, 26)
    senkou_a = [None if t is None or k is None else (t+k)/2 for t, k in zip(tenkan, kijun)]
    senkou_b = _mid(highs, lows, 52)
    cloud_top = _last([max(a, b) if a is not None and b is not None else None for a, b in zip(senkou_a, senkou_b)])
    cloud_bot = _last([min(a, b) if a is not None and b is not None else None for a, b in zip(senkou_a, senkou_b)])

    # Supertrend (10, 3)
    st_trend = None; st_val = None
    fup = fdn = None; prev_st = None
    for i in range(n):
        a = atr14[i]
        if a is None:
            continue
        mid = (highs[i]+lows[i])/2
        up, dn = mid + 3*a, mid - 3*a
        if fup is None:
            fup, fdn = up, dn
        else:
            fup = up if (up < fup or closes[i-1] > fup) else fup
            fdn = dn if (dn > fdn or closes[i-1] < fdn) else fdn
        if prev_st is None:
            prev_st = fup if closes[i] <= fup else fdn
        elif prev_st == fup and closes[i] > fup:
            prev_st = fdn
        elif prev_st == fdn and closes[i] < fdn:
            prev_st = fup
        st_val = prev_st
    st_trend = 1 if price > st_val else -1

    # Parabolic SAR (simplified, AF 0.02 step, max 0.2)
    sar = [None]*n
    if n > 2:
        uptrend = closes[-1] > closes[0]
        ep = highs[0] if uptrend else lows[0]
        s = lows[0] if uptrend else highs[0]
        af = 0.02
        for i in range(1, n):
            sar[i] = s
            if uptrend:
                if lows[i] < s:
                    uptrend = False; s = ep; ep = lows[i]; af = 0.02
                else:
                    if highs[i] > ep:
                        ep = highs[i]; af = min(af+0.02, 0.2)
                    s = min(s + af*(ep-s), lows[i-1], lows[i] if i > 1 else lows[i])
            else:
                if highs[i] > s:
                    uptrend = True; s = ep; ep = highs[i]; af = 0.02
                else:
                    if lows[i] < ep:
                        ep = lows[i]; af = min(af+0.02, 0.2)
                    s = max(s + af*(ep-s), highs[i-1], highs[i] if i > 1 else highs[i])
    sar_last = _last(sar)

    # Aroon (25)
    aroon_up = aroon_dn = None
    if n >= 25:
        w_h, w_l = highs[-25:], lows[-25:]
        aroon_up = 100*(25 - (24 - w_h.index(max(w_h))))/25
        aroon_dn = 100*(25 - (24 - w_l.index(min(w_l))))/25

    # VWAP (cumulative over the whole window, approx. for daily bars)
    vwap = sum((h+l+c)/3 * v for h, l, c, v in zip(highs, lows, closes, vols)) / sum(vols) if sum(vols) else price

    # OBV
    obv = [0.0]*n
    for i in range(1, n):
        obv[i] = obv[i-1] + (vols[i] if closes[i] > closes[i-1] else -vols[i] if closes[i] < closes[i-1] else 0.0)
    obv_trend = 1 if obv[-1] > obv[-20] else -1 if obv[-1] < obv[-20] else 0

    # Chaikin Money Flow (20)
    cmf = None
    mfvs, vs = [], []
    for i in range(n):
        rng = highs[i]-lows[i]
        mf = ((closes[i]-lows[i])-(highs[i]-closes[i]))/rng if rng else 0.0
        mfvs.append(mf*vols[i]); vs.append(vols[i])
    if n >= 20 and sum(vs[-20:]):
        cmf = sum(mfvs[-20:])/sum(vs[-20:])

    # MFI (14)
    mfi = None
    tp = [(h+l+c)/3 for h, l, c in zip(highs, lows, closes)]
    pos = neg = 0.0
    for i in range(1, min(15, n)):
        flow = tp[i]*vols[i]
        if tp[i] > tp[i-1]:
            pos += flow
        elif tp[i] < tp[i-1]:
            neg += flow
    if neg:
        mfi = 100 - 100/(1+pos/neg)
    elif pos:
        mfi = 100.0

    # Force Index (13 EMA of close-change * volume)
    fi_raw = [0.0] + [(closes[i]-closes[i-1])*vols[i] for i in range(1, n)]
    fi = _last(ema(fi_raw, 13))

    def ind(name, value, vote, expl):
        return {"name": name, "value": (round(value, 4) if isinstance(value, float) else value),
                "vote": vote, "explanation": expl}

    def v(series):
        return _last(series)
    def pv(series):
        return _prev(series)

    inds = [
        ind("SMA 20 trend", v(s20), 1 if price > v(s20) else -1,
            "Price above its 20-day average is bullish; below is bearish."),
        ind("SMA 50 trend", v(s50), 1 if price > v(s50) else -1,
            "Price above its 50-day average is bullish; below is bearish."),
        ind("SMA 200 trend", v(s200), 0 if v(s200) is None else (1 if price > v(s200) else -1),
            "Price above its 200-period average is in a long-term uptrend. Neutral when fewer than 200 bars exist (e.g. weekly view)."),
        ind("SMA 20 / 50 cross", (v(s20)-v(s50)) if v(s20) and v(s50) else 0, 1 if v(s20) > v(s50) else -1,
            "SMA 20 above SMA 50 is a short-term bullish cross."),
        ind("SMA 50 / 200 cross", (v(s50)-v(s200)) if v(s50) and v(s200) else 0, 0 if not v(s50) or not v(s200) else (1 if v(s50) > v(s200) else -1),
            "SMA 50 above SMA 200 is a golden cross; below is a death cross. Neutral when fewer than 200 bars exist."),
        ind("EMA 20 trend", v(e20), 1 if price > v(e20) else -1,
            "Price above its 20-day EMA is bullish; below is bearish."),
        ind("EMA 50 trend", v(e50), 1 if price > v(e50) else -1,
            "Price above its 50-day EMA is bullish; below is bearish."),
        ind("EMA 12 / 26 cross", (v(e12)-v(e26)) if v(e12) and v(e26) else 0, 1 if v(e12) > v(e26) else -1,
            "Short EMA above long EMA shows rising momentum."),
        ind("MACD line vs signal", (v(mline)-v(msig)) if v(mline) is not None and v(msig) is not None else 0,
            1 if v(mline) > v(msig) else -1, "MACD above its signal line is bullish."),
        ind("MACD histogram", v(mhist) or 0, 1 if (v(mhist) or 0) > 0 else -1,
            "A rising/positive MACD histogram shows strengthening momentum."),
        ind("RSI (14)", v(rsi14), 1 if 50 < v(rsi14) < 70 else -1 if v(rsi14) < 50 else 0,
            "RSI above 50 is bullish; above 70 is overbought, below 30 oversold."),
        ind("Stochastic %K", v(stoch_k), 1 if v(stoch_k) > v(stoch_d) else -1,
            "%K above %D is bullish; above 80 overbought, below 20 oversold."),
        ind("CCI (20)", v(cci), 1 if v(cci) > 0 else -1,
            "CCI above zero shows upward momentum; below zero, downward."),
        ind("Williams %R (14)", v(willr), 1 if v(willr) > -50 else -1,
            "Williams %R above -50 is bullish; below -80 is oversold."),
        ind("ROC (14)", v(roc), 1 if v(roc) > 0 else -1,
            "Positive rate of change means price is rising over 14 periods."),
        ind("Ultimate Oscillator", v(uo), 1 if v(uo) > 50 else -1,
            "Ultimate Oscillator above 50 is bullish; below 30 oversold."),
        ind("Awesome Oscillator", v(ao), 1 if v(ao) > 0 else -1,
            "Awesome Oscillator above zero shows bullish momentum."),
        ind("ADX trend strength", v(adx), 1 if v(dip) > v(dim) and v(adx) > 20 else -1 if v(dim) > v(dip) and v(adx) > 20 else 0,
            "ADX above 20 with +DI above -DI is a strong uptrend; the reverse is a strong downtrend."),
        ind("Bollinger %B", v(pctb), 1 if v(pctb) > 0.5 else -1,
            "%B above 0.5 means price is in the upper half of its Bollinger Bands."),
        ind("Donchian Channel (20)", (price - (v(don_dn) or price)), 1 if price > ((v(don_up) + v(don_dn)) / 2) else -1,
            "Price in the upper half of its 20-period Donchian Channel is bullish; lower half is bearish."),
        ind("Ichimoku Cloud", price, 1 if cloud_top and price > cloud_top else -1 if cloud_bot and price < cloud_bot else 0,
            "Price above the Ichimoku cloud is bullish; below it is bearish; inside is neutral."),
        ind("Supertrend", st_val, st_trend, "Price above the Supertrend line is bullish; below is bearish."),
        ind("Parabolic SAR", sar_last, 1 if sar_last and price > sar_last else -1,
            "Price above the SAR dots is bullish; below is bearish."),
        ind("Aroon Up / Down", (aroon_up - aroon_dn) if aroon_up is not None else 0,
            1 if aroon_up > aroon_dn else -1, "Aroon Up above Aroon Down shows a recent high is fresher than a recent low."),
        ind("VWAP", vwap, 1 if price > vwap else -1,
            "Price above VWAP is bullish for the period; below is bearish."),
        ind("OBV trend", obv[-1], obv_trend, "Rising On-Balance Volume over 20 periods confirms buying pressure."),
        ind("Chaikin Money Flow (20)", cmf, 1 if cmf and cmf > 0 else -1,
            "Positive money flow means buying pressure over 20 periods."),
        ind("Money Flow Index (14)", mfi, 1 if mfi and 50 < mfi < 80 else -1 if mfi and mfi < 50 else 0,
            "MFI above 50 is bullish; above 80 overbought, below 20 oversold."),
        ind("Force Index (13)", fi, 1 if fi and fi > 0 else -1,
            "Positive Force Index means volume-backed upward force."),
        ind("ATR (14) — volatility", v(atr14), 0,
            "ATR measures volatility only; it does not vote up or down, so it is neutral."),
    ]
    assert len(inds) == 30, f"expected 30 indicators, got {len(inds)}"
    votes = sum(i["vote"] for i in inds)
    # ATR is neutral by design; score over the 29 voting indicators, scaled to -100..100
    voting = [i for i in inds if i["name"] != "ATR (14) — volatility"]
    score = round(sum(i["vote"] for i in voting) / len(voting) * 100)
    if score >= 50:
        verdict = "Strong Up"
    elif score >= 20:
        verdict = "Up"
    elif score > -20:
        verdict = "Neutral"
    elif score >= -50:
        verdict = "Down"
    else:
        verdict = "Strong Down"

    chart_bars = bars[-120:]
    chart = {
        "dates": [b["date"] for b in chart_bars],
        "close": [b["close"] for b in chart_bars],
        "sma20": [round(x, 2) if x is not None else None for x in sma([b["close"] for b in chart_bars], 20)],
        "sma50": [round(x, 2) if x is not None else None for x in sma([b["close"] for b in chart_bars], 50)],
        "volume": [b["volume"] for b in chart_bars],
    }
    return inds, score, verdict, chart
