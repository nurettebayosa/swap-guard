"""Gather the facts for one swap: Jupiter quote, CoinGecko onchain prices, Solana mint state."""
from __future__ import annotations

import asyncio
import os

import httpx

from .rules import verdict

JUP = "https://lite-api.jup.ag/swap/v1/quote"
SOL = "So11111111111111111111111111111111111111112"
# Issuers whose freeze authority / permanent delegate is expected (regulated stablecoins, tokenized stocks).
KNOWN_ISSUERS = {
    "EPjFWdd5AufqSSqeM2qN1xzybapC8G4wEGGkZwyTDt1v": "Circle (USDC)",
    "Es9vMFrzaCERmJfrF4H2FYD4KCoNkY11McCe8BenwNYB": "Tether (USDT)",
    "2b1kV6DkPAnxd5ixfnxCpjxmKwqjjaYmCZfHsFu24GXo": "Paxos (PYUSD)",
    "XsoCS1TfEyfFhfvj8EtZ528L3CaKBDBRqRapnBbDF2W": "Backed Finance (xStocks)",
    "Xs8S1uUs1zvS2p7iwtsG3b6fkhpvmwz4GYU3gWAmWHZ": "Backed Finance (xStocks)",
    "XsDoVfqeBukxuZHWhdvWHBhgEHjGNst4MLodqsJHzoB": "Backed Finance (xStocks)",
    "Xsc9qvGR1efVDFGLrVsmkzv3qi45LTBjeUKSPmx9qEh": "Backed Finance (xStocks)",
    "XsbEhLAtcf6HdfpFZ5xEMdqW8nfAvcsP5bdudRLJzJp": "Backed Finance (xStocks)",
    "XsCPL9dNWBMvFtTmwcCA5v3xWPSMEBCszbQdiLLq6aN": "Backed Finance (xStocks)",
    "Xsa62P5mvPszXL1krVUnU5ar38bBSVcWAB6fmPCo5Zu": "Backed Finance (xStocks)",
    "Xs3eBt7uRfJX8QUs4suhyU8p2M6DoUDrJyWBa8LLZsg": "Backed Finance (xStocks)",
    "XspzcW1PRtgf6Wj92HCiZdjzKCyFekVD8P5Ueh3dRMX": "Backed Finance (xStocks)",
}


def known_issuer(mint: str) -> str | None:
    return KNOWN_ISSUERS.get(mint)


def _key() -> str:
    return (os.environ.get("COINGECKO_PRO_API_KEY") or "").replace(chr(0xFEFF), "").strip()


def _cg() -> tuple[str, dict]:
    k = _key()
    if k:
        return "https://pro-api.coingecko.com/api/v3/onchain", {"x-cg-pro-api-key": k}
    return "https://api.geckoterminal.com/api/v2", {}


async def _tokens(c: httpx.AsyncClient, mints: list[str]) -> dict:
    base, h = _cg()
    r = await c.get(f"{base}/networks/solana/tokens/multi/{','.join(mints)}", headers=h)
    r.raise_for_status()
    out = {}
    for t in r.json().get("data") or []:
        a = t["attributes"]
        out[a["address"]] = {"symbol": a.get("symbol"), "decimals": a.get("decimals"),
                             "price_usd": float(a["price_usd"]) if a.get("price_usd") else None,
                             "liquidity_usd": float(a.get("total_reserve_in_usd") or 0)}
    return out


async def _mint(c: httpx.AsyncClient, mint: str) -> dict:
    rpc = os.environ.get("SOLANA_RPC_URL", "https://api.mainnet-beta.solana.com")
    r = await c.post(rpc, json={"jsonrpc": "2.0", "id": 1, "method": "getAccountInfo",
                                "params": [mint, {"encoding": "jsonParsed"}]})
    r.raise_for_status()
    info = ((((r.json().get("result") or {}).get("value") or {}).get("data") or {}).get("parsed") or {}).get("info") or {}
    exts = {e.get("extension") for e in info.get("extensions") or []}
    return {"freeze_authority": info.get("freezeAuthority"), "mint_authority": info.get("mintAuthority"),
            "permanent_delegate": "permanentDelegate" in exts, "decimals": info.get("decimals")}


async def check_swap(input_mint: str, output_mint: str, amount: float, slippage_bps: int = 50) -> dict:
    """amount is in whole input tokens (e.g. 1.5 SOL)."""
    async with httpx.AsyncClient(timeout=20) as c:
        toks, out_mint_state = await asyncio.gather(_tokens(c, [input_mint, output_mint]), _mint(c, output_mint))
        ti, to = toks.get(input_mint) or {}, toks.get(output_mint) or {}
        dec_in = ti.get("decimals")
        if dec_in is None:
            dec_in = (await _mint(c, input_mint)).get("decimals")
        raw = int(round(amount * 10 ** int(dec_in)))
        q = await c.get(JUP, params={"inputMint": input_mint, "outputMint": output_mint, "amount": raw,
                                      "slippageBps": slippage_bps})
        q.raise_for_status()
        quote = q.json()
    dec_out = to.get("decimals") if to.get("decimals") is not None else out_mint_state.get("decimals")
    out_amount = int(quote["outAmount"]) / 10 ** int(dec_out)
    in_usd = amount * ti["price_usd"] if ti.get("price_usd") else None
    out_usd = out_amount * to["price_usd"] if to.get("price_usd") else None
    facts = {"in_usd": in_usd, "out_usd": out_usd, "out_price_known": bool(to.get("price_usd") and ti.get("price_usd")),
             "price_impact_pct": float(quote.get("priceImpactPct") or 0) * 100,
             "out_liquidity_usd": to.get("liquidity_usd"),
             "out_freeze_authority": out_mint_state.get("freeze_authority"),
             "out_permanent_delegate": out_mint_state.get("permanent_delegate"),
             "out_known_issuer": known_issuer(output_mint)}
    v = verdict(facts)
    return {**v, "input": {"mint": input_mint, "symbol": ti.get("symbol"), "amount": amount,
                           "price_usd": ti.get("price_usd"), "value_usd": in_usd},
            "output": {"mint": output_mint, "symbol": to.get("symbol"), "quoted_amount": out_amount,
                       "price_usd": to.get("price_usd"), "value_usd": out_usd,
                       "liquidity_usd": to.get("liquidity_usd"), **{k: out_mint_state[k] for k in
                       ("freeze_authority", "mint_authority", "permanent_delegate")}},
            "quote": {"source": "Jupiter", "price_impact_pct": facts["price_impact_pct"],
                      "route": [r["swapInfo"].get("label") for r in quote.get("routePlan") or []],
                      "slippage_bps": slippage_bps},
            "sources": {"prices_and_liquidity": "CoinGecko onchain API /networks/solana/tokens/multi",
                        "mint_state": "Solana RPC getAccountInfo (jsonParsed)",
                        "quote": "Jupiter swap API /quote"}}
