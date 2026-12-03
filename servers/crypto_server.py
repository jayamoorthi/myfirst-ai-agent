import os
import logging
import httpx
from mcp.server.mcpserver import MCPServer

logging.basicConfig(level=logging.INFO)
mcp = MCPServer("CryptoAPI")


@mcp.tool()
async def get_crypto_price(coin_id: str, currency: str = "usd") -> str:
    """
    Fetch the current market price and 24h change of a cryptocurrency.

    Args:
        coin_id: The CoinGecko coin ID (e.g., 'bitcoin', 'ethereum', 'solana').
        currency: Target fiat currency (e.g., 'usd', 'sgd', 'eur').
    """
    url = "https://coingecko.com"
    params = {
        "ids": coin_id.lower().strip(),
        "vs_currencies": currency.lower().strip(),
        "include_24hr_change": "true",
    }

    headers = {}
    if api_key := os.getenv("COINGECKO_API_KEY"):
        headers["x-cg-demo-api-key"] = api_key

    async with httpx.AsyncClient(timeout=10.0) as client:
        response = await client.get(url, params=params, headers=headers)
        response.raise_for_status()
        data = response.json()

    coin_data = data.get(coin_id.lower())
    if not coin_data:
        return f"No price data found for '{coin_id}'."

    price = coin_data.get(currency.lower())
    change = coin_data.get(f"{currency.lower()}_24h_change", 0.0)
    return f"{coin_id.capitalize()}: {price} {currency.upper()} (24h change: {change:.2f}%)"

if __name__ == "__main__":
    mcp.run()
