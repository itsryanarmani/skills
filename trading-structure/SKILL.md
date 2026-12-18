---
name: trading-structure
description: "Use after trading-regime to choose a defined-risk options structure for a view: cash-secured put, put credit spread, iron condor, call or put debit spread, or calendar, across equities, gold, silver, bonds, FX, and crypto ETFs. Maps volatility regime and IV versus realized volatility to premium selling or premium buying, with default expiries, deltas, profit targets, and time exits. Step 2 of the trading-desk family."
---

# trading-structure

Pick the structure that fits the regime and the view. Then send the exact
strikes to [trading-pretrade-gate](../trading-pretrade-gate/SKILL.md).

## Choose

| Regime and pricing | View | Structure |
| --- | --- | --- |
| Calm, IV above RV20 or IV rank 30 or higher | Neutral to bullish | Put credit spread, or cash-secured put if assignment is acceptable and the notional fits the cap |
| Calm, IV above RV20 or IV rank 30 or higher | Neutral, range-bound | Iron condor |
| Calm or caution, IV below RV20 | Directional | Call debit spread (bullish) or put debit spread (bearish) |
| IV cheap in the front month, event later | Expect a move after the front expiry | Calendar spread (gate it by hand; the script does not price calendars) |
| Risk-off or unknown | Any | No new short premium. Hold, hedge, or wait. |

Cash-secured puts and covered positions need the full cash or shares. When
the cash-secured notional would exceed the max-loss cap, use a spread.

Non-options routes belong here too: a cash ETF position in gold, silver,
bonds, or a crypto ETF has max loss equal to the amount invested, so it fits
the cap directly. Check it by hand against the five gates.

## Defaults for short premium

From the tastylive mechanics, used as starting points:

- Enter near 45 days to expiry.
- Short strikes near 16 to 30 delta.
- Take profit at 50% of the credit.
- Manage or roll at 21 days to expiry.

## Why this works, and when it fails

- The volatility risk premium is the tendency of implied volatility to
  exceed later realized volatility. Selling premium harvests it, and the
  cost is left-tail losses. See Euan Sinclair, *Positional Option Trading*,
  and Kris Abdelmessih's Moontower writing on VRP, skew, and term structure.
- Compare a forecast of realized volatility with implied volatility before
  selling. If the forecast is higher, do not sell.
- Dealer hedging flows (gamma, vanna, charm) can move prices around expiry.
  See Cem Karsan and SpotGamma. Treat flow reads as context, not a trigger.
- Guard against overfitting. A rule tuned on one period needs out-of-sample
  checks. See Marcos Lopez de Prado and Ernest Chan on backtest rigor.

## Output

One candidate: ticker, structure, expiry, strikes, and the reason it fits
the regime. Then run the gate.
