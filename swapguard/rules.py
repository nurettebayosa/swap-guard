"""The verdict. Pure function, no network, unit-tested."""
from __future__ import annotations

BLOCK_GAP_PCT = -5.0      # quote returns 5% less value than the market price says
WARN_GAP_PCT = -1.5
WARN_IMPACT_PCT = 1.0
BLOCK_LIQ_USD = 10_000    # output token liquidity across all pools
WARN_LIQ_USD = 50_000


def verdict(f: dict) -> dict:
    """f: in_usd, out_usd, price_impact_pct, out_liquidity_usd, out_freeze_authority, out_price_known.

    Returns {decision: allow|warn|block, gap_pct, reasons[]}. Every reason quotes the number behind it.
    """
    reasons, decision = [], "allow"

    def bump(level, why):
        nonlocal decision
        order = {"allow": 0, "warn": 1, "block": 2}
        if order[level] > order[decision]:
            decision = level
        reasons.append({"level": level, "reason": why})

    gap = None
    if not f.get("out_price_known") or not f.get("in_usd"):
        bump("block", "no market price for one side of the trade, so the quote cannot be checked")
    else:
        gap = (f["out_usd"] / f["in_usd"] - 1) * 100
        if gap <= BLOCK_GAP_PCT:
            bump("block", f"quote is worth {-gap:.2f}% less than market value (limit {-BLOCK_GAP_PCT:.0f}%)")
        elif gap <= WARN_GAP_PCT:
            bump("warn", f"quote is worth {-gap:.2f}% less than market value")
    if f.get("price_impact_pct") is not None and f["price_impact_pct"] >= WARN_IMPACT_PCT:
        bump("warn", f"price impact {f['price_impact_pct']:.2f}%: trade is large for the pools")
    liq = f.get("out_liquidity_usd") or 0
    if liq < BLOCK_LIQ_USD:
        bump("block", f"output token has ${liq:,.0f} liquidity across all pools (minimum ${BLOCK_LIQ_USD:,})")
    elif liq < WARN_LIQ_USD:
        bump("warn", f"output token liquidity is thin: ${liq:,.0f}")
    known = f.get("out_known_issuer")
    if f.get("out_freeze_authority") and not known:
        bump("warn", "output token has a live freeze authority: the issuer can freeze your balance")
    if f.get("out_permanent_delegate") and not known:
        bump("block", "output token has a permanent delegate: the issuer can move your balance")
    if known and (f.get("out_freeze_authority") or f.get("out_permanent_delegate")):
        reasons.append({"level": "info", "reason": f"issuer controls (freeze/delegate) belong to a known regulated issuer: {known}"})
    if decision == "allow" and not any(r["level"] != "info" for r in reasons):
        reasons.append({"level": "allow", "reason": "quote within 1.5% of market value, liquidity and token authorities OK"})
    return {"decision": decision, "gap_pct": None if gap is None else round(gap, 3), "reasons": reasons}
