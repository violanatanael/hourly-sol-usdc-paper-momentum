"""Deterministic hourly paper-trading bot: slow cross-sectional momentum, risk-capped.

Idea, in one breath: most hourly crypto moves are noise, so this bot waits for
12 hours of evidence, holds only the strongest few symbols by a 12h/24h momentum
blend, rebalances every 12 hours, and steps aside from any symbol whose trend
has turned or that has fallen 6% from its cost. Paper money only; no real funds,
no leverage, no shorts. It makes no promise of profit: the rules it follows are
about surviving the 72-hour window (drawdown guardrail 25%, at least 8 trades)
while staying invested enough to have a chance against buy-and-hold.

Rules (all deterministic, no clock / environment / randomness):
- History: every symbol's latest close per batch, warm-up bars included.
- First decision on the first tradable batch with at least 12 bars of history;
  then a rebalance every 12 tradable batches.
- Score = 0.6 * 12-bar return + 0.4 * 24-bar return (24-bar leg uses the
  earliest close available while history is still shorter than 24 bars).
- Hold the top TOP_N symbols scoring above -0.5%; sell held symbols outside
  that set (buys then wait one batch, since a sell's proceeds cannot fund a
  buy in the same reply).
- Size: target 24% of equity per symbol (under the 25% weight cap), topped up
  or trimmed back toward target at each rebalance, which also keeps the trade
  count comfortably above the 8-trade guardrail over a 72-bar window.
- Stop: any position worth 6% less than its cost is sold on the next reply,
  checked every batch, not only at rebalances.
- Slippage bound 300 bps: wide enough for hourly memecoin moves, tight enough
  to refuse a fill that has already run far away from the decision close.
"""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "vendor"))
import makefun_bars

TOP_N = 3
LOOKBACK_FAST = 12
LOOKBACK_SLOW = 24
REBALANCE_EVERY = 12
TARGET_BPS = 2400          # 24% of equity per symbol; cap is 2500 bps
MIN_SCORE = -0.005         # step aside below -0.5% blended momentum: a small
                           # tolerance, so a flat leader is held, a falling one is not
STOP_LOSS = 0.06           # sell a position 6% under its cost
MAX_SLIPPAGE_BPS = 300

history = {}               # symbol -> [latest close per batch, or None]
tradable = 0               # tradable batches seen so far
next_rebalance = None      # tradable count of the next rebalance batch
pending_want = None        # symbols to buy on the batch after sells


def score(symbol):
    closes = [c for c in history.get(symbol, []) if c is not None]
    if len(closes) <= LOOKBACK_FAST:
        return None
    now = closes[-1]
    fast = now / closes[-1 - LOOKBACK_FAST] - 1.0
    slow_ref = closes[-1 - LOOKBACK_SLOW] if len(closes) > LOOKBACK_SLOW else closes[0]
    slow = now / slow_ref - 1.0
    return 0.6 * fast + 0.4 * slow


def buys(state, want):
    """Buy/top-up each wanted symbol toward TARGET_BPS of equity, cash permitting."""
    fees = state.hello["fees"]
    min_notional = int(fees["min_notional_quote_units"])
    target = TARGET_BPS * state.equity // 10000
    cash = state.cash
    orders = []
    for symbol in want:
        if state.close(symbol) is None:
            continue
        held = state.positions.get(symbol)
        held_value = state.value(symbol, held.qty) if held else 0
        room = state.weight_room(symbol)
        amount = min(target - held_value, room, cash)
        if amount >= min_notional:
            orders.append({"side": "buy", "symbol": symbol,
                           "notional_quote_units": amount,
                           "max_slippage_bps": MAX_SLIPPAGE_BPS})
            cash -= amount
    return orders


def trims(state, want):
    """Sell the part of a wanted position that sits well above target weight."""
    target = TARGET_BPS * state.equity // 10000
    orders = []
    for symbol in want:
        held = state.positions.get(symbol)
        if not held:
            continue
        value = state.value(symbol, held.qty)
        excess = value - target
        if excess > state.equity // 100 and value > 0:  # >1% of equity over target
            qty = held.qty * excess // value
            if 0 < qty < held.qty:
                orders.append({"side": "sell", "symbol": symbol, "qty": qty,
                               "max_slippage_bps": MAX_SLIPPAGE_BPS})
    return orders


def on_batch(state, batch):
    global tradable, next_rebalance, pending_want
    for entry in state.hello["symbols"]:
        symbol = entry["symbol"]
        history.setdefault(symbol, []).append(state.close(symbol))
    if state.warming_up:
        return []
    tradable += 1

    # Buys deferred from a rebalance whose sells filled at this batch's open.
    if pending_want is not None:
        want, pending_want = pending_want, None
        return buys(state, want)

    # Hourly stop-loss, independent of the rebalance clock: a position that
    # is already 6% under water does not get to wait for the next rebalance.
    stops = []
    for symbol, held in sorted(state.positions.items()):
        value = state.value(symbol, held.qty)
        if held.cost > 0 and value < held.cost * (1.0 - STOP_LOSS):
            stops.append({"side": "sell", "symbol": symbol, "qty": held.qty,
                          "max_slippage_bps": MAX_SLIPPAGE_BPS})
    if stops:
        return stops

    if next_rebalance is None:
        if all(score(s["symbol"]) is None for s in state.hello["symbols"]):
            return []
        next_rebalance = tradable
    if tradable < next_rebalance:
        return []
    next_rebalance = tradable + REBALANCE_EVERY

    ranked = []
    for entry in state.hello["symbols"]:
        symbol = entry["symbol"]
        value = score(symbol)
        if value is not None and state.close(symbol) is not None:
            ranked.append((value, symbol))
    ranked.sort(key=lambda item: (-item[0], item[1]))
    want = [symbol for value, symbol in ranked[:TOP_N] if value > MIN_SCORE]

    sells = [{"side": "sell", "symbol": symbol, "qty": held.qty,
              "max_slippage_bps": MAX_SLIPPAGE_BPS}
             for symbol, held in sorted(state.positions.items()) if symbol not in want]
    if sells:
        pending_want = want
        return sells
    return trims(state, want) or buys(state, want)


if __name__ == "__main__":
    makefun_bars.run(on_batch)
