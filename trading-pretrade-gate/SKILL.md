---
name: trading-pretrade-gate
description: "Use before staging any options or ETF trade to check the exact ticket against five gates: regime, volatility risk premium or IV rank, liquidity, catalysts and tax, and worst-case max loss versus the cap. Includes a script that prices cash-secured puts, put credit spreads, iron condors, and debit spreads from live chains, solves IV and delta, and exits 0 only when every automated check passes. Step 3 of the trading-desk family."
---

# trading-pretrade-gate

A ticket goes to [trading-desk](../trading-desk/SKILL.md) for staging only
when all five gates pass. One failure means no trade or a different ticket.

## The five gates

| # | Gate | Pass condition |
| --- | --- | --- |
| 1 | Regime | `calm`. `caution` passes only for debit structures. `risk-off` and `unknown` fail. |
| 2 | VRP / IV rank | For credit structures, short-leg IV above 20-day realized volatility, or IV rank 30 or higher from your own IV log (manual). |
| 3 | Liquidity | Open interest at least 500 on each leg, and bid-ask spread at most 10% of mid or at most $0.05. |
| 4 | Catalysts and tax | No earnings before expiry unless the trade is an intentional earnings trade. Check CPI, PCE, jobs, and central bank dates. Check wash-sale or superficial-loss windows before re-entering a recent loss. |
| 5 | Sizing and margin | Worst-case max loss at or below the cap. Buying power covers it without new margin borrowing. |

## Run it

```bash
pip install yfinance pandas numpy vollib
python3 trading-regime/scripts/regime.py > regime.json
python3 trading-pretrade-gate/scripts/pretrade_gate.py --ticker SPY \
  --expiry 2027-01-29 --structure pcs --short-put 650 --long-put 640 \
  --max-loss-cap 2000 --regime regime.json --no-earnings --buying-power 2500
```

| Structure | Strike arguments |
| --- | --- |
| `csp` | `--short-put` |
| `pcs` | `--short-put` above `--long-put` |
| `ic` | `pcs` legs plus `--short-call` below `--long-call` |
| `cds` | `--long-call` below `--short-call` |
| `pds` | `--long-put` above `--short-put` |

The script prints JSON with each leg's bid, ask, mid, solved IV, delta, and
open interest, the net credit or debit, max gain, max loss, return on risk,
annualized return on risk (best case, if held to expiry), and one verdict per gate. Exit code 0 means the automated checks pass. Add `--no-earnings` only for an ETF or index. Gate 5 fails without `--buying-power`, the cash available without new margin borrowing.

## Limits

- Free data has no IV history, so IV rank is not computed. Keep a daily log
  of ATM IV if you want IV rank.
- Yahoo chains can be delayed or show a stale last close. Confirm prices on
  the broker ticket before approval.
- Gate 4 checks earnings only and fails when the date is unknown. Macro dates and tax windows are manual checks. The script does not price calendar spreads or cash ETF positions; check those by hand against the five gates.
- Max loss for a cash-secured put assumes the stock goes to zero.
- For filings and event checks, SEC EDGAR tools such as `edgartools` help.
