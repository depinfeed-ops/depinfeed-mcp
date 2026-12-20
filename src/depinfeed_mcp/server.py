import json
import os
from pathlib import Path

import httpx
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

PAID_ENDPOINT_PRICES_USD = {
    "summary": 0.01,
    "gas_screener": 0.02,
    "depin_health": 0.03,
    "network_compare": 0.04,
    "batch": 0.05,
}

mcp = MCPServer("DePINFeed", version="0.1.4")


def _api_base_url() -> str:
    return os.getenv("DEPINFEED_API_URL", DEFAULT_API_URL).rstrip("/")


def _normalize_csv(networks: str, max_items: int | None = None) -> list[str]:
    items = [n.strip().lower() for n in networks.split(",") if n.strip()]
    if max_items is not None:
        items = items[:max_items]
    return items


def _build_x402_client() -> tuple[x402HttpxClient, str]:
    base_url = _api_base_url()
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
async def list_supported_networks() -> str:
    """List all supported DePIN and blockchain networks and metric schemas (free, no x402 payment)."""
    url = f"{_api_base_url()}/v1/networks"
    async with httpx.AsyncClient(timeout=30.0) as http:
        resp = await http.get(url)
        resp.raise_for_status()
        return json.dumps(resp.json(), indent=2)


@mcp.tool()
async def get_telemetry_status() -> str:
    """Inspect SQLite cache freshness ages per network (free, no x402 payment)."""
    url = f"{_api_base_url()}/v1/telemetry/status"
    async with httpx.AsyncClient(timeout=30.0) as http:
        resp = await http.get(url)
        resp.raise_for_status()
        return json.dumps(resp.json(), indent=2)


@mcp.tool()
async def preflight_telemetry_check(
    endpoint: str = "summary",
    networks: str = "solana",
    stale_after_seconds: int = 120,
) -> str:
    """Free preflight check combining /v1/networks and /v1/telemetry/status with USDC cost estimate."""
    ep_key = endpoint.strip().lower().replace("-", "_")
    if ep_key not in PAID_ENDPOINT_PRICES_USD:
        raise ValueError(
            f"Unknown endpoint '{endpoint}'. Expected one of: {', '.join(PAID_ENDPOINT_PRICES_USD)}"
        )

    requested = _normalize_csv(networks)
    base_url = _api_base_url()
    async with httpx.AsyncClient(timeout=30.0) as http:
        nets_resp = await http.get(f"{base_url}/v1/networks")
        nets_resp.raise_for_status()
        status_resp = await http.get(f"{base_url}/v1/telemetry/status")
        status_resp.raise_for_status()

    nets_payload = nets_resp.json()
    status_payload = status_resp.json()

    supported_keys = set()
    if isinstance(nets_payload, dict):
        nets_obj = nets_payload.get("networks")
        if isinstance(nets_obj, dict):
            supported_keys = {str(k).lower() for k in nets_obj.keys()}
        elif isinstance(nets_obj, list):
            supported_keys = {str(k).lower() for k in nets_obj}

    statuses = status_payload.get("networks", status_payload) if isinstance(status_payload, dict) else {}
    per_network = []
    for net in requested:
        entry = statuses.get(net) if isinstance(statuses, dict) else None
        age = entry.get("age_seconds") if isinstance(entry, dict) else None
        is_stale = isinstance(age, (int, float)) and age > stale_after_seconds
        per_network.append(
            {
                "network": net,
                "supported": (net in supported_keys) if supported_keys else None,
                "age_seconds": age,
                "stale": is_stale,
            }
        )

    report = {
        "endpoint": ep_key,
        "network": DEFAULT_NETWORK,
        "asset": "USDC",
        "estimated_price_usd": PAID_ENDPOINT_PRICES_USD[ep_key],
        "payer_key_configured": bool(os.environ.get("PAYER_PRIVATE_KEY", "").strip()),
        "stale_after_seconds": stale_after_seconds,
        "networks": per_network,
    }
    return json.dumps(report, indent=2)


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
    clean_nets = ",".join(_normalize_csv(networks, max_items=16))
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
    clean_nets = ",".join(_normalize_csv(networks, max_items=6))
    http, base_url = _build_x402_client()
    async with http:
        resp = await http.get(
            f"{base_url}/v1/telemetry/network-compare",
            params={"networks": clean_nets},
        )
        resp.raise_for_status()
        return json.dumps(resp.json(), indent=2)


def main() -> None:
    mcp.run(transport="stdio")


if __name__ == "__main__":
    main()
