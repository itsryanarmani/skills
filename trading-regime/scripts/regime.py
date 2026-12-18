#!/usr/bin/env python3
"""Regime snapshot: VIX term structure, SKEW, BTC DVOL, cross-asset trend, RV20, ATM IV.
Usage: python3 regime.py [--tickers SPY,QQQ,IWM,GLD,SLV,TLT,UUP,IBIT] [--dte 45]
Needs: pip install yfinance pandas numpy. A value that fails to load is null, never guessed."""
import argparse, csv, datetime as dt, io, json, math, time, urllib.request

CBOE = "https://cdn.cboe.com/api/global/us_indices/daily_prices/{}_History.csv"
DVOL = "https://www.deribit.com/api/v2/public/get_volatility_index_data?currency=BTC&resolution=1D&start_timestamp={}&end_timestamp={}"


def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    return urllib.request.urlopen(req, timeout=30).read().decode()


def cboe(sym):  # SKEW files name the value column SKEW, not CLOSE
    rows = list(csv.DictReader(io.StringIO(get(CBOE.format(sym)))))
    return [(r["DATE"], float(r.get("CLOSE") or r[sym])) for r in rows]


def attempt(fn, key, out):
    try:
        out.update(fn())
    except Exception as e:
        out[key] = str(e)


def cboe_block():
    out = {}
    try:
        vix, v3m = cboe("VIX"), cboe("VIX3M")
        year = sorted(c for _, c in vix[-252:])
        ratio = vix[-1][1] / v3m[-1][1]
        out.update(as_of=vix[-1][0], vix=vix[-1][1], vix3m=v3m[-1][1], vix_vix3m=round(ratio, 3),
                   term_structure="contango" if ratio < 1 else "backwardation",
                   vix_1y_percentile=round(sum(c <= vix[-1][1] for c in year) / len(year), 2))
    except Exception as e:
        out["cboe_error"] = str(e)
    try:
        out["skew"] = cboe("SKEW")[-1][1]
    except Exception as e:
        out["skew_error"] = str(e)
    return out


def dvol_block():
    end = int(time.time() * 1000)
    closes = [r[4] for r in json.loads(get(DVOL.format(end - 8 * 86400000, end)))["result"]["data"]]
    return dict(btc_dvol=closes[-1], btc_dvol_7d_change=round(closes[-1] - closes[0], 2))


def atm_iv(tk, spot, dte):
    today = dt.date.today()
    if not tk.options:
        return {}
    exp = min(tk.options, key=lambda e: abs((dt.date.fromisoformat(e) - today).days - dte))
    ch, ivs = tk.option_chain(exp), []
    for side in (ch.calls, ch.puts):
        side = side[(side.bid > 0) & (side.ask > 0)]
        if not side.empty:
            ivs.append(float(side.iloc[(side.strike - spot).abs().argsort()[:1]].iloc[0].impliedVolatility))
    if not ivs:
        return {}
    return dict(expiry=exp, dte=(dt.date.fromisoformat(exp) - today).days, atm_iv=round(sum(ivs) / len(ivs), 4))


def asset(sym, dte):
    import numpy as np, yfinance as yf
    tk = yf.Ticker(sym)
    h = tk.history(period="1y")["Close"].dropna()
    if len(h) < 60:
        return dict(ticker=sym, error="not enough price history")
    spot, sma50 = float(h.iloc[-1]), float(h.tail(50).mean())
    sma200 = float(h.tail(200).mean()) if len(h) >= 200 else None
    trend = "unknown" if sma200 is None else "up" if spot > sma50 > sma200 else "down" if spot < sma50 < sma200 else "mixed"
    rv20 = float(np.log(h / h.shift(1)).dropna().tail(20).std() * math.sqrt(252))
    row = dict(ticker=sym, last_close_date=str(h.index[-1].date()), spot=round(spot, 2),
               ret_20d=round(spot / float(h.iloc[-21]) - 1, 4), trend=trend, rv20=round(rv20, 4))
    row.update(atm_iv(tk, spot, dte))
    if "atm_iv" in row:
        row["iv_minus_rv20"] = round(row["atm_iv"] - rv20, 4)
    return row


def label(v):
    if "vix_vix3m" not in v or "btc_dvol" not in v:
        return "unknown"  # a missing core input or crypto filter fails closed
    pct = v["vix_1y_percentile"]
    if v["term_structure"] == "backwardation" or pct >= 0.9:
        return "risk-off"
    return "caution" if pct >= 0.7 or v.get("btc_dvol_7d_change", 0) >= 15 else "calm"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tickers", default="SPY,QQQ,IWM,GLD,SLV,TLT,UUP,IBIT")
    ap.add_argument("--dte", type=int, default=45)
    a = ap.parse_args()
    vol = {}
    vol.update(cboe_block())
    attempt(dvol_block, "deribit_error", vol)
    vol["regime"] = label(vol)
    assets = []
    for s in filter(None, map(str.strip, a.tickers.split(","))):
        try:
            assets.append(asset(s, a.dte))
        except Exception as e:
            assets.append(dict(ticker=s, error=str(e)))
    now = dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")
    print(json.dumps(dict(volatility=vol, assets=assets, generated_utc=now), indent=2))


if __name__ == "__main__":
    main()
