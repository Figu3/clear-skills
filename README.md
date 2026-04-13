# Clear Protocol — Claude Code Skills

Two [Claude Code](https://claude.com/claude-code) skills for monitoring [Clear Protocol](https://clear.money), a stablecoin swap protocol on Ethereum mainnet.

## Skills

### `/clear-fees` — Fee & Volume Analyzer

Pulls volume, fee, and P&L data from the [Stablehype](https://stablehype.xyz) API (backed by Cloudflare D1).

```bash
# Full history
/clear-fees

# Last 7 days
/clear-fees --days 7
```

**Output**: volume totals, fee breakdown (swap/spread/passive), LP costs, net revenue, daily + weekly aggregation with WoW growth %.

### `/clear-rates` — Rate Comparison

Queries Clear's on-chain `previewSwap` and compares against KyberSwap and CoW Protocol quotes across all routes and sizes.

```bash
# Default sizes (500, 1000, 2500, 5000, 10000, 20000)
/clear-rates

# Custom sizes
/clear-rates 1000 5000 20000
```

**Output**: oracle prices, vault composition, per-route rate comparison tables, summary of where Clear wins/loses.

## Installation

Copy skills to your Claude Code skills directory:

```bash
# Global skills
cp -r clear-fees clear-rates ~/.claude/skills/

# Or project-level
cp -r clear-fees clear-rates .claude/skills/
```

## Requirements

- [Claude Code](https://claude.com/claude-code)
- Python 3 (for `clear-fees` script)
- [Foundry](https://book.getfoundry.sh/) (`cast` CLI for `clear-rates`)
- Ethereum RPC endpoint (Alchemy, Infura, etc.)

## Data Sources

- **Volume & P&L**: [Stablehype API](https://stablecoin-api.pharos-api.workers.dev) (Cloudflare D1)
- **Rates**: On-chain `previewSwap` via `cast call`
- **Aggregator quotes**: KyberSwap API, CoW Protocol API

## License

MIT
