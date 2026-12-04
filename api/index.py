import re

from fastapi import FastAPI, Query
from fastapi.responses import HTMLResponse, JSONResponse

from swapguard.check import check_swap
from swapguard.page import PAGE

app = FastAPI(title="Swap Guard")
MINT = re.compile(r"^[1-9A-HJ-NP-Za-km-z]{32,44}$")


@app.get("/", response_class=HTMLResponse)
async def home():
    return PAGE


@app.get("/api/check")
async def api_check(input_mint: str = Query(..., alias="in"), output_mint: str = Query(..., alias="out"),
                    amount: float = Query(..., gt=0, le=1_000_000), slippage_bps: int = Query(50, ge=1, le=1000)):
    if not (MINT.match(input_mint) and MINT.match(output_mint)) or input_mint == output_mint:
        return JSONResponse({"error": "give two different Solana mint addresses"}, status_code=400)
    try:
        return await check_swap(input_mint, output_mint, amount, slippage_bps)
    except Exception as e:  # upstream quote or price failure: an agent must treat this as block
        return JSONResponse({"decision": "block", "reasons": [{"level": "block",
                             "reason": f"could not check the swap ({type(e).__name__}), so do not sign it"}]},
                            status_code=502)
