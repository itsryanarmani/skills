#!/usr/bin/env python3
"""Check one defined-risk options ticket against the five pre-trade gates.
Structures: csp, pcs, ic, cds, pds. Exit 0 only when every gate passes.
Needs: pip install yfinance pandas numpy vollib
Example: python3 pretrade_gate.py --ticker SPY --expiry 2027-01-29 --structure pcs \
  --short-put 650 --long-put 640 --max-loss-cap 2000 --regime regime.json"""
import argparse, contextlib, datetime as dt, io, json, math, sys

# structure -> legs as (name, option type, strike argument, side); side -1 = short, +1 = long
LEGS = {
    "csp": [("short_put", "p", "short_put", -1)],
    "pcs": [("short_put", "p", "short_put", -1), ("long_put", "p", "long_put", 1)],
    "pds": [("long_put", "p", "long_put", 1), ("short_put", "p", "short_put", -1)],
    "cds": [("long_call", "c", "long_call", 1), ("short_call", "c", "short_call", -1)],
    "ic": [("short_put", "p", "short_put", -1), ("long_put", "p", "long_put", 1),
           ("short_call", "c", "short_call", -1), ("long_call", "c", "long_call", 1)],
}
# structure -> strike order that must hold, as (lower argument, higher argument)
ORDER = {"pcs": [("long_put", "short_put")], "pds": [("short_put", "long_put")],
         "cds": [("long_call", "short_call")],
         "ic": [("long_put", "short_put"), ("short_call", "long_call")]}


def solve(flag, spot, strike, t, r, price):
    try:
        from vollib.black_scholes.implied_volatility import implied_volatility
        from vollib.black_scholes.greeks.analytical import delta
        iv = implied_volatility(price, spot, strike, t, r, flag)
        return round(iv, 4), round(delta(flag, spot, strike, t, r, iv), 3)
    except Exception:
        return None, None


def earnings_date(tk, override):
    if override:
        return override
    try:
        with contextlib.redirect_stderr(io.StringIO()):  # ETFs have no calendar
            dates = (tk.calendar or {}).get("Earnings Date") or []
        return str(dates[0])[:10] if dates else None
    except Exception:
        return None


def main():
    import numpy as np, yfinance as yf
    ap = argparse.ArgumentParser()
    ap.add_argument("--ticker", required=True)
    ap.add_argument("--expiry", required=True)
    ap.add_argument("--structure", required=True, choices=sorted(LEGS))
    for k in ("short-put", "long-put", "short-call", "long-call"):
        ap.add_argument("--" + k, type=float)
    ap.add_argument("--contracts", type=int, default=1)
    ap.add_argument("--max-loss-cap", type=float, required=True)
    ap.add_argument("--regime", help="JSON from trading-regime/scripts/regime.py")
    ap.add_argument("--earnings", help="YYYY-MM-DD; overrides the Yahoo calendar")
    ap.add_argument("--rate", type=float, default=0.04)
    ap.add_argument("--no-earnings", action="store_true", help="the underlying has no earnings (ETF, index)")
    ap.add_argument("--buying-power", type=float, help="cash or buying power available without new margin borrowing")
    a = ap.parse_args()
    k = {n: getattr(a, n) for n in ("short_put", "long_put", "short_call", "long_call")}
    s = a.structure
    if any(k[arg] is None for _, _, arg, _ in LEGS[s]):
        raise SystemExit("missing a strike argument for " + s)
    if any(not k[lo] < k[hi] for lo, hi in ORDER.get(s, [])):
        raise SystemExit("strikes are in the wrong order for " + s)

    tk = yf.Ticker(a.ticker)
    closes = tk.history(period="3mo")["Close"].dropna()
    spot = float(closes.iloc[-1])
    expiry = dt.date.fromisoformat(a.expiry)
    dte = (expiry - dt.date.today()).days
    chain = tk.option_chain(a.expiry)

    legs, net, short_ivs = [], 0.0, []
    for name, typ, arg, side in LEGS[s]:
        df = chain.puts if typ == "p" else chain.calls
        hit = df[df.strike == k[arg]]
        if hit.empty:
            raise SystemExit(f"strike {k[arg]} not listed")
        row = hit.iloc[0]
        bid, ask = float(row.bid), float(row.ask)
        m = (bid + ask) / 2 if bid > 0 and ask > 0 else None
        net = None if m is None or net is None else net - side * m
        iv, delta = solve(typ, spot, k[arg], max(dte, 1) / 365, a.rate, m) if m else (None, None)
        if side == -1 and iv:
            short_ivs.append(iv)
        oi = 0 if row.openInterest != row.openInterest else int(row.openInterest)
        spread = ask - bid
        liquid = m is not None and oi >= 500 and (spread <= 0.05 or spread <= 0.10 * m)
        legs.append(dict(leg=name, strike=k[arg], bid=bid, ask=ask, mid=m, iv_solved=iv, delta=delta,
                         open_interest=oi, liquid=bool(liquid)))
    if net is None:
        print(json.dumps(dict(error="a leg has no bid or ask; cannot price", legs=legs), indent=2))
        sys.exit(2)

    n, credit = a.contracts * 100, s in ("csp", "pcs", "ic")
    if s == "csp":
        width = k["short_put"]  # cash-secured: assignment cost, stock to zero
    elif s in ("pcs", "ic"):
        width = k["short_put"] - k["long_put"]
        if s == "ic":
            width = max(width, k["long_call"] - k["short_call"])
    elif s == "cds":
        width = k["short_call"] - k["long_call"]
    else:
        width = k["long_put"] - k["short_put"]
    gain, loss = (net * n, (width - net) * n) if credit else (-net * n, -net * n)
    if not credit:
        gain = (width + net) * n

    g = {}
    reg = json.load(open(a.regime))["volatility"].get("regime", "unknown") if a.regime else "unknown"
    g["1_regime"] = dict(regime=reg, **{"pass": reg == "calm" or (reg == "caution" and not credit)})
    rv20 = float(np.log(closes / closes.shift(1)).dropna().tail(20).std() * math.sqrt(252))
    iv = sum(short_ivs) / len(short_ivs) if short_ivs else None
    g["2_vrp"] = dict(short_leg_iv=iv, rv20=round(rv20, 4),
                     iv_rank="not in free data; keep a daily ATM IV log",
                     **{"pass": (not credit) or (iv is not None and bool(iv > rv20))})
    g["3_liquidity"] = dict(**{"pass": all(l["liquid"] for l in legs)})
    earn = earnings_date(tk, a.earnings)
    try:
        before = bool(earn) and dt.date.today() <= dt.date.fromisoformat(earn[:10]) <= expiry
        earn_ok = bool(earn) or a.no_earnings
    except ValueError:
        before, earn_ok = False, False
    g["4_catalysts"] = dict(earnings=earn, earnings_before_expiry=before, **{"pass": earn_ok and not before},
                           note="fails when the earnings date is unknown unless --no-earnings (ETF or index); check macro dates and wash or superficial-loss rules by hand")
    bp_ok = a.buying_power is not None and loss <= a.buying_power
    g["5_sizing"] = dict(max_loss=round(loss, 2), cap=a.max_loss_cap, buying_power=a.buying_power,
                        **{"pass": 0 < loss <= a.max_loss_cap and bp_ok},
                        note="fails without --buying-power; pass only cash available without new margin borrowing")
    out = dict(ticker=a.ticker, spot=round(spot, 2), expiry=a.expiry, dte=dte, structure=s,
               contracts=a.contracts, legs=legs, max_gain=round(gain, 2), max_loss=round(loss, 2))
    out["net_credit" if credit else "net_debit"] = round(abs(net), 2)
    if loss > 0 and dte > 0:
        out["return_on_risk"] = round(gain / loss, 3)
        out["annualized_on_risk"] = round(gain / loss * 365 / dte, 3)
    out["gates"], out["verdict"] = g, "PASS" if all(x["pass"] for x in g.values()) else "FAIL"
    print(json.dumps(out, indent=2))
    sys.exit(0 if out["verdict"] == "PASS" else 1)


if __name__ == "__main__":
    main()
