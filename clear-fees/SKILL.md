---
name: clear-fees
description: Analyze Clear Protocol swap fees on Ethereum mainnet. Use when asked about Clear fees, Clear revenue, Clear swap volume, iouGHO/iouUSDC mints, or treasury income. Triggers on "clear fees", "how much did we make", "clear revenue", "clear volume", "iou mints", "treasury fees".
---

# Clear Protocol Fee Analyzer

Analyzes Clear Protocol volume, fees, and P&L using Stablehype's D1 database as the source of truth.

## How It Works

Pulls from two Stablehype API endpoints:
- **`/api/swap-volume`** — daily volume and swap counts (complete, tracks all Clear swaps)
- **`/api/clear-pnl`** — fee breakdown by period (swap fees, spread fees, passive/Aave yield, LP costs, net revenue)

## Usage

Run the analysis script:

```bash
python3 "/Users/figue/Desktop/Vibe Coding/.claude/skills/clear-fees/scripts/analyze.py"
```

### Options

- `--days N` — Only show last N days (maps to closest PnL period: 1d, 7d, 30d, 90d)
- `--json` — Output raw JSON for further processing

### Example Commands

```bash
# Full history
python3 .claude/skills/clear-fees/scripts/analyze.py

# Last 7 days only
python3 .claude/skills/clear-fees/scripts/analyze.py --days 7

# JSON output for piping
python3 .claude/skills/clear-fees/scripts/analyze.py --json
```

## Output

The script produces:
1. **P&L summary** — swap fees, spread fees, passive (Aave) yield, LP share, net revenue
2. **Daily breakdown** — volume and swap count per active day
3. **Weekly aggregation** — with week-over-week growth %
4. **Annualized yield** — net revenue projected on current TVL

## Fee Structure

Clear Protocol charges fees on swaps by minting IOU tokens:
- **66.7% (2/3)** → Clear Treasury
- **33.3% (1/3)** → LP

Revenue comes from three sources:
- **Swap fees** — IOU mints on each swap
- **Spread fees** — bid/ask spread captured
- **Passive fees** — Aave yield on underlying assets (offsets GSM fees, no contract)

## Data Source

All data from Stablehype D1 (`https://stablecoin-api.pharos-api.workers.dev`).
This is more accurate than on-chain event scanning, which missed ~75% of swaps.
