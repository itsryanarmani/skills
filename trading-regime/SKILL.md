---
name: trading-regime
description: "Use to read the market regime before choosing a trade: VIX and VIX3M term structure, VIX percentile, SKEW, and BTC DVOL as a 24/7 crypto risk filter, plus a cross-asset scan of equities (SPY, QQQ, IWM), gold (GLD), silver (SLV), bonds (TLT), the US dollar (UUP), and bitcoin (IBIT) with trend, 20-day realized volatility, and ATM implied volatility. Step 1 of the trading-desk family."
---

# trading-regime

Decide whether the market favors selling premium, buying premium, or no
trade, and which asset class has the cleanest setup. Run this before
[trading-structure](../trading-structure/SKILL.md).

## Run it

```bash
pip install yfinance pandas numpy
python3 trading-regime/scripts/regime.py > regime.json
```

Sources, all free and public: Cboe daily history CSVs for VIX, VIX3M, and
SKEW; the Deribit public API for BTC DVOL; Yahoo Finance via `yfinance` for
prices and option chains. If VIX, VIX3M, or BTC DVOL fails to load, the
regime becomes "unknown". A SKEW failure is recorded but does not change it. Treat "unknown" as no trade until it is fixed.

## Read the volatility block

| Signal | Reading |
| --- | --- |
| VIX / VIX3M below 1.0 | Contango. Normal term structure. |
| VIX / VIX3M at or above 1.0 | Backwardation. Stress. No new short premium. |
| VIX 1-year percentile at or above 0.90 | Risk-off. |
| VIX 1-year percentile 0.70 to 0.90 | Caution. |
| BTC DVOL up 15 or more points in 7 days | Caution. Crypto stress often leads weekend and Monday gaps. |
| SKEW well above its usual range (about 115 to 145) | Tail hedging demand is high. Size down short puts. |

The script labels the result `calm`, `caution`, `risk-off`, or `unknown`.
The thresholds are desk defaults, not fitted parameters. Adjust them only
with logged evidence.

## Read the asset rows

- `trend`: up when spot > 50-day average > 200-day average, down for the
  reverse, otherwise mixed.
- `rv20`: annualized 20-day realized volatility.
- `atm_iv`: average of the ATM call and put implied volatility for the
  expiry nearest `--dte` (default 45).
- `iv_minus_rv20`: positive means options price more movement than the
  stock recently delivered, which favors selling premium. Negative favors
  buying premium or waiting.

Crypto enters as a risk filter and through listed products such as `IBIT`.
Spot crypto, FX, and futures need their own venue and risk rules; this
family sizes only defined-risk listed options and cash ETFs.

## Output

Pass `regime.json` to the gate. Report the regime label, the top one or two
candidate tickers with their `iv_minus_rv20`, and any data errors.
