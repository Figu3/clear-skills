#!/usr/bin/env python3
"""
Clear Protocol Fee Analyzer
Primary data source: Stablehype API (D1 database).
Combines /api/swap-volume (daily volume + swap counts) with /api/clear-pnl (fee breakdown).
"""

import json
import sys
import argparse
import urllib.request
from datetime import datetime, timedelta
from typing import Optional

# ── Constants ──────────────────────────────────────────────────────────────────

STABLEHYPE_API = "https://stablecoin-api.pharos-api.workers.dev"


# ── API Helpers ───────────────────────────────────────────────────────────────

def fetch_json(url: str) -> dict:
    """Fetch JSON from Stablehype API."""
    req = urllib.request.Request(url, headers={"User-Agent": "clear-fees/1.0"})
    with urllib.request.urlopen(req, timeout=15) as resp:
        return json.loads(resp.read().decode())


# ── Main Analysis ─────────────────────────────────────────────────────────────

def analyze(
    days: Optional[int] = None,
    output_json: bool = False,
):
    # 1. Fetch both endpoints
    volume_data = fetch_json(f"{STABLEHYPE_API}/api/swap-volume")
    pnl_data = fetch_json(f"{STABLEHYPE_API}/api/clear-pnl")

    total_volume = volume_data["volumeUSD"]
    total_swaps = volume_data["swapCount"]
    daily = volume_data.get("daily", [])

    # Filter to days with activity
    active_days = [d for d in daily if d["volumeUSD"] > 0]

    # Apply --days filter
    if days:
        cutoff = (datetime.utcnow() - timedelta(days=days)).strftime("%Y-%m-%d")
        active_days = [d for d in active_days if d["date"] >= cutoff]
        total_volume = sum(d["volumeUSD"] for d in active_days)
        total_swaps = sum(d["swapCount"] for d in active_days)

    # Pick matching PnL period
    periods = {p["days"]: p for p in pnl_data.get("periods", [])}
    total_assets = pnl_data.get("latestTotalAssetsUSD", 0)

    if days and days <= 1:
        pnl = periods.get(1, {})
    elif days and days <= 7:
        pnl = periods.get(7, {})
    elif days and days <= 30:
        pnl = periods.get(30, {})
    else:
        pnl = periods.get(90, periods.get(30, {}))

    # 2. Output
    if output_json:
        print(json.dumps({
            "volume": {"totalUSD": total_volume, "swapCount": total_swaps, "daily": active_days},
            "pnl": pnl,
            "totalAssetsUSD": total_assets,
        }, indent=2))
        return

    # ── Header ────────────────────────────────────────────────────────────
    period_label = f"Last {days} days" if days else "All time"
    print(f"\n{'═' * 70}")
    print(f"  CLEAR PROTOCOL — {period_label}")
    print(f"{'═' * 70}")

    # ── P&L Summary ───────────────────────────────────────────────────────
    swap_fees = pnl.get("swapFeesUSD", 0)
    spread_fees = pnl.get("spreadFeesUSD", 0)
    passive_fees = pnl.get("passiveFeesUSD", 0)
    total_fees = pnl.get("totalFeesUSD", 0)
    lp_revenue = pnl.get("lpRevenueUSD", 0)
    net_revenue = pnl.get("netRevenueUSD", 0)
    rebalance_count = pnl.get("rebalanceCount", 0)
    pnl_swaps = pnl.get("swapCount", 0)

    print(f"\n  Volume:          ${total_volume:>14,.2f}  ({total_swaps} swaps)")
    print(f"  Total Assets:    ${total_assets:>14,.2f}")
    print()
    print(f"  ┌─ Revenue Breakdown ───────────────────────┐")
    print(f"  │  Swap fees:      ${swap_fees:>10,.2f}               │")
    print(f"  │  Spread fees:    ${spread_fees:>10,.2f}               │")
    print(f"  │  Passive fees:   ${passive_fees:>10,.2f}  (Aave yield) │")
    print(f"  │  ─────────────────────────────             │")
    print(f"  │  Total fees:     ${total_fees:>10,.2f}               │")
    print(f"  │  LP revenue:    -${lp_revenue:>10,.2f}  (LP share)   │")
    print(f"  │  ═════════════════════════════             │")
    print(f"  │  Net revenue:    ${net_revenue:>10,.2f}               │")
    print(f"  └────────────────────────────────────────────┘")

    if total_volume > 0:
        avg_bps = total_fees / total_volume * 10000
        print(f"\n  Avg fee rate:    {avg_bps:.1f} bps")
    print(f"  Rebalances:      {rebalance_count}")

    # Annualized yield on TVL
    if total_assets > 0 and pnl.get("days"):
        annualized = (net_revenue / pnl["days"]) * 365 / total_assets * 100
        print(f"  Net yield (ann): {annualized:.1f}% on ${total_assets:,.0f} TVL")

    # ── Daily Breakdown ───────────────────────────────────────────────────
    if active_days:
        print(f"\n  {'Date':<12} {'Volume ($)':>14} {'Swaps':>7}")
        print(f"  {'─' * 35}")
        for d in active_days:
            print(f"  {d['date']:<12} {d['volumeUSD']:>14,.2f} {d['swapCount']:>7}")

    # ── Weekly Aggregation ────────────────────────────────────────────────
    if len(active_days) > 7:
        from collections import defaultdict
        weekly = defaultdict(lambda: {"vol": 0, "swaps": 0})
        for d in active_days:
            dt = datetime.strptime(d["date"], "%Y-%m-%d")
            week_start = (dt - timedelta(days=dt.weekday())).strftime("%Y-%m-%d")
            weekly[week_start]["vol"] += d["volumeUSD"]
            weekly[week_start]["swaps"] += d["swapCount"]

        print(f"\n  {'Week of':<12} {'Volume ($)':>14} {'Swaps':>7} {'WoW':>8}")
        print(f"  {'─' * 43}")
        prev_vol = None
        for week, wd in sorted(weekly.items()):
            wow = ""
            if prev_vol and prev_vol > 0:
                pct = (wd["vol"] - prev_vol) / prev_vol * 100
                wow = f"{pct:>+6.0f}%"
            print(f"  {week:<12} {wd['vol']:>14,.2f} {wd['swaps']:>7} {wow:>8}")
            prev_vol = wd["vol"]

    print()


# ── CLI ───────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Clear Protocol Fee Analyzer (Stablehype)")
    parser.add_argument("--days", type=int, default=None, help="Only show last N days")
    parser.add_argument("--json", action="store_true", help="Output raw JSON")
    args = parser.parse_args()

    analyze(days=args.days, output_json=args.json)
