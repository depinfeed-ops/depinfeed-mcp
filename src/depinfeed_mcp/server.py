import json
import os
from pathlib import Path

from dotenv import load_dotenv
from eth_account import Account
from mcp.server.mcpserver import MCPServer
from x402 import x402Client
from x402.http.clients import x402HttpxClient
from x402.mechanisms.evm import EthAccountSigner
from x402.mechanisms.evm.exact import ExactEvmScheme

load_dotenv(Path("/home/pi/depin-x402-api/.env"))
load_dotenv()

DEFAULT_API_URL = "https://api.depinfeed.com"
DEFAULT_NETWORK = "eip155:8453"

mcp = MCPServer("DePINFeed", version="0.1.2")


def _build_x402_client() -> tuple[x402HttpxClient, str]:
    base_url = os.getenv("DEPINFEED_API_URL", DEFAULT_API_URL).rstrip("/")
    payer_key = os.environ.get("PAYER_PRIVATE_KEY", "").strip()
    if not payer_key:
        raise RuntimeError(
            "PAYER_PRIVATE_KEY is required to sign x402 USDC payments on Base (eip155:8453)."
        )
    signer = EthAccountSigner(Account.from_key(payer_key))
    client = x402Client()
    client.register(DEFAULT_NETWORK, ExactEvmScheme(signer=signer))
    return x402HttpxClient(client, timeout=60.0), base_url


@mcp.tool()
async def get_telemetry_summary(network: str) -> str:
    """Fetch normalized telemetry for a single network ($0.01 USDC on Base via x402)."""
    clean_net = network.strip().lower()
    http, base_url = _build_x402_client()
    async with http:
        resp = await http.get(f"{base_url}/v1/telemetry/summary", params={"network": clean_net})
        resp.raise_for_status()
        return json.dumps(resp.json(), indent=2)


@mcp.tool()
async def get_telemetry_batch(networks: str) -> str:
    """Fetch batch telemetry across up to 16 comma-separated networks ($0.05 USDC on Base via x402)."""
    clean_nets = ",".join(n.strip().lower() for n in networks.split(",") if n.strip())
    http, base_url = _build_x402_client()
    async with http:
        resp = await http.get(f"{base_url}/v1/telemetry/batch", params={"networks": clean_nets})
        resp.raise_for_status()
        return json.dumps(resp.json(), indent=2)


@mcp.tool()
async def get_gas_screener() -> str:
    """Rank live EVM gas prices and UTXO fee rates across 8 chains ($0.02 USDC on Base via x402)."""
    http, base_url = _build_x402_client()
    async with http:
        resp = await http.get(f"{base_url}/v1/telemetry/gas-screener")
        resp.raise_for_status()
        return json.dumps(resp.json(), indent=2)


@mcp.tool()
async def get_depin_health() -> str:
    """Fetch DePIN wireless, compute & storage telemetry snapshot ($0.03 USDC on Base via x402)."""
    http, base_url = _build_x402_client()
    async with http:
        resp = await http.get(f"{base_url}/v1/telemetry/depin-health")
        resp.raise_for_status()
        return json.dumps(resp.json(), indent=2)


@mcp.tool()
async def compare_networks(networks: str = "solana,base,akash,filecoin") -> str:
    """Compare status, cache state & metrics across 2-6 networks ($0.04 USDC on Base via x402)."""
    http, base_url = _build_x402_client()
    async with http:
        resp = await http.get(
            f"{base_url}/v1/telemetry/network-compare",
            params={"networks": networks},
        )
        resp.raise_for_status()
        return json.dumps(resp.json(), indent=2)


def main() -> None:
    mcp.run(transport="stdio")


if __name__ == "__main__":
    main()
