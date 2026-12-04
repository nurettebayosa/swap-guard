"""MCP server: lets any agent (Claude, Cursor, Solana Agent Kit, ...) check a swap before signing.

Run:  python -m swapguard.mcp_server        (stdio transport)
"""
from mcp.server.mcpserver import MCPServer

from .check import check_swap as _check

server = MCPServer("swap-guard")


@server.tool()
async def check_swap(input_mint: str, output_mint: str, amount: float, slippage_bps: int = 50) -> dict:
    """Check a Solana swap before signing it.

    Gets the Jupiter quote, values both sides at CoinGecko onchain market prices, reads the output
    token's mint on Solana (freeze authority, permanent delegate) and its liquidity across all pools.
    Returns decision "allow", "warn" or "block", the quote's gap to market value in percent, and a
    reason with the number behind it for every flag. Do not sign a swap whose decision is "block".

    amount is in whole input tokens (1.5 means 1.5 SOL, not lamports).
    """
    return await _check(input_mint, output_mint, amount, slippage_bps)


def main():
    server.run()


if __name__ == "__main__":
    main()
