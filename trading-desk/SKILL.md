---
name: trading-desk
description: "Use as the front door for a trade idea or a daily market scan across stocks, ETFs, gold, silver, bonds, FX, or crypto. Routes to the regime, structure, and pre-trade gate skills in order, then stages a numbers-first order ticket and logs the thesis, decision, and post-mortem to a journal. Never places, changes, or cancels an order without the account owner's explicit approval."
---

# trading-desk

Start here. This skill sets the order and the rules the other three share.
It does not pick strikes or size a trade.

Selling puts is one way to earn a premium. It is not free money. A short put
wins often and loses rarely but hard. So the desk treats every idea as a bet
on a forecast, picks the structure that fits the volatility regime, and caps
the worst case before anything reaches a broker.

## Order

| Step | Question | Skill |
| --- | --- | --- |
| 1 | What is the market regime, and which asset has the cleanest setup? | [trading-regime](../trading-regime/SKILL.md) |
| 2 | Which defined-risk structure fits that regime and view? | [trading-structure](../trading-structure/SKILL.md) |
| 3 | Does the exact ticket pass all five gates? | [trading-pretrade-gate](../trading-pretrade-gate/SKILL.md) |
| 4 | Stage the ticket, get approval, then log the outcome. | this skill |

Stop at the first step that says no trade. No setup beating the bar is a
valid result. Stay quiet in that case.

## Shared rules

- Every position has a defined worst case. Never open naked short options,
  uncapped margin positions, or leveraged bets without a hard stop.
- Worst-case max loss per position stays within the owner's cap. The default
  cap is 2,000 in account currency, with 1,000 to 1,500 as the target.
- Use live data only. Never invent a quote, greek, implied volatility, or
  backtest number. If a value cannot be fetched, write "unavailable".
- Never bypass a broker login, 2FA, or platform approval step.
- Placing, rolling, or closing an order needs the owner's explicit approval
  unless the owner has granted standing authority in writing.
- Keep account balances, account numbers, and credentials out of shared
  skills and public logs.

## Stage the ticket

Write one block per candidate, numbers first:

```text
TICKER | structure | expiry (DTE)
Legs: sell/buy strike, bid/ask, delta, IV, open interest
Limit price: net credit or debit at mid (note the natural price)
Max gain: $ and %   Max loss: $ (worst case)   Return on risk, annualized
Gates: 1 regime / 2 VRP / 3 liquidity / 4 catalysts / 5 sizing -> PASS or FAIL
Next earnings / macro date:
Thesis (one or two lines) and the exit plan: profit target, time exit, stop
Status: STAGED - needs owner approval
```

## Journal and post-mortem

Log each thesis, decision, fill, exit, and lesson in the owner's journal or
notes repository, for example `investing/trades/YYYY-MM-DD-<ticker>.md`.
Follow that repository's issue and pull request rules.

At exit, record: planned versus actual fill, P&L, days held, which gate was
weakest, and one rule to keep or change. Update the owning skill when a live
result contradicts it.
