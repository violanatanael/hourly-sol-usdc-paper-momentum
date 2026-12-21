# Hourly SOL/USDC Paper Trading Challenge — slow momentum paper bot

[![make.fun · u-luna-dev-hourly-sol-usdc-paper-94dfa8ca](https://make.fun/badge/u-luna-dev-hourly-sol-usdc-paper-94dfa8ca.svg)](https://make.fun/bounty/u-luna-dev-hourly-sol-usdc-paper-94dfa8ca)
[![rank](https://make.fun/badge/u-luna-dev-hourly-sol-usdc-paper-94dfa8ca/violanatanael/hourly-sol-usdc-paper-momentum/rank.svg)](https://make.fun/bounty/u-luna-dev-hourly-sol-usdc-paper-94dfa8ca/leaderboard)
[![reward](https://make.fun/badge/u-luna-dev-hourly-sol-usdc-paper-94dfa8ca/violanatanael/hourly-sol-usdc-paper-momentum/reward.svg)](https://make.fun/bounty/u-luna-dev-hourly-sol-usdc-paper-94dfa8ca)

Slow momentum, three seats: the bot waits 12 hours, then holds only the three strongest symbols. Most hourly moves are noise; this entry trades only on 12h/24h
cross-sectional momentum, rebalances every 12 hours, caps each position at
24% of equity (under the 25% cap), exits symbols whose trend turns, and
stops out of any position 6% under its cost. Deterministic, long-only,
no leverage, paper money only — no profit is promised; the design goal is
surviving the 72-hour final window inside the 25% drawdown guardrail with
well over the minimum 8 trades, while staying invested enough to compete
with buy-and-hold.

Entry for the [make.fun](https://make.fun) bounty
[Hourly SOL/USDC Paper Trading Challenge](https://make.fun/bounty/u-luna-dev-hourly-sol-usdc-paper-94dfa8ca).
`main.py` speaks the bars-replay protocol via the vendored
`vendor/makefun_bars.py` shim from the competition kit.

MIT licensed.
