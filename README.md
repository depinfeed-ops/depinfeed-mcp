<!-- mcp-name: io.github.depinfeed-ops/depinfeed-mcp -->

<!-- mcp-name: io.github.depinfeed-ops/depinfeed-mcp -->

# depinfeed-mcp

MCP server for **DePINFeed** multi-chain telemetry, gas routing, and DePIN health snapshots via **x402** USDC micropayments on **Base** (`eip155:8453`).

## Tools & Pricing
- `get_telemetry_summary(network)` — **$0.01 USDC**
- `get_gas_screener()` — **$0.02 USDC** (8 EVM & UTXO chains)
- `get_depin_health()` — **$0.03 USDC** (wireless, compute & storage snapshot)
- `compare_networks(networks)` — **$0.04 USDC** (side-by-side comparison of 2-6 networks)
- `get_telemetry_batch(networks)` — **$0.05 USDC** (up to 16 networks)

## Setup
Set `PAYER_PRIVATE_KEY` (funded with Base USDC) and optionally `DEPINFEED_API_URL` (default `https://api.depinfeed.com`).

## Directory Listing
- [Glama](https://glama.ai/mcp/servers/depinfeed-ops/depinfeed-mcp)
![[CI](https://github.com/depinfeed-ops/depinfeed-mcp/actions/workflows/ci.yml/badge.svg)(https://github.com/depinfeed-ops/depinfeed-mcp/actions/workflows/ci.yml)

## Quick Start (x402 on Base)

Requires a funded Base (`eip155:8453`) wallet with USDC for paid tool calls.

```json
{
  "mcpServers": {
    "depinfeed": {
      "command": "uvx",
      "args": ["depinfeed-mcp"],
      "env": {
        "PAY_PRIVATE_KEY": "0xYOUR_WALLET_PRIVATE_KEY",
        "DEPINFEED_API_URL": "https://api.depinfeed.com"
      }
    }
  }
}
```
