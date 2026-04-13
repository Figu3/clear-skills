---
name: clear-rates
description: Compare Clear Protocol swap rates against KyberSwap and CoW Protocol across all open routes and sizes. Use when checking if Clear is competitive, diagnosing volume issues, or monitoring route health.
allowed-tools: Bash, Read
---

# Clear Rates Comparison

## Purpose

Query Clear Protocol's live swap rates and compare against the best aggregator quotes (KyberSwap, CoW Protocol) across all open routes at multiple swap sizes. Outputs a single table showing where Clear wins, loses, and by how much.

## When to Use

- Checking if Clear has competitive rates during a depeg event
- Diagnosing why volume isn't flowing through Clear
- Monitoring route health (which pairs work, which revert)
- Before/after adding TVL to see impact on routing

## Contract Addresses

```
RPC="https://eth-mainnet.g.alchemy.com/v2/ph0FUrSi6-8SvDzvJYtc1"
SWAP="0x35e22BcC2c60c8a721cb36cE47ad562860A2D9CB"
VAULT="0x294Cef3Ba0ea16e93F983f8DB86cEC50caED4e9f"
ORACLE="0xFb31c9Fe8d2D02AC04379ab2Cc6e840ede2e613C"
USDC="0xa0b86991c6218b36c1d19d4a2e9eb0ce3606eb48"
USDT="0xdac17f958d2ee523a2206206994597c13d831ec7"
GHO="0x40d16fc0246ad3160ccc09b8d0d3a2cd28ae6c2f"
USDS="0xdc035d45d973e3ec169d2276ddab16f1e407384f"
USDe="0x4c9edd5852cd905f086c759e8383e09bff1e68b3"
```

## Instructions

### Default sizes (if none specified): 500, 1000, 2500, 5000, 10000, 20000

### Step 1: Oracle Prices & Depeg Levels

Fetch oracle prices for all 5 tokens. Show depeg in bps vs $1.00.

```bash
for TOKEN in USDC USDT GHO USDS USDe; do
  cast call $ORACLE "getUSDPrice(address)(uint256)" $TOKEN_ADDR --rpc-url $RPC
done
```

Format as:
```
TOKEN   PRICE       DEPEG
USDC    $0.999978   0.2 bps
USDT    $0.999445   5.6 bps
...
```

### Step 2: Vault Composition

Fetch per-token assets to show available liquidity:

```bash
cast call $VAULT "tokenAssets(address)(uint256)" $TOKEN_ADDR --rpc-url $RPC
cast call $VAULT "totalAssets()(uint256)" --rpc-url $RPC
```

Format as:
```
TOKEN   BALANCE      %
USDC    $18,899    37.7%
USDT    $24,733    49.4%
...
Total:  $50,071
```

### Step 3: Clear Previews (All Routes)

Test ALL pair combinations. Use the **deployed** previewSwap signature (5 params with bool):

```bash
cast call $SWAP "previewSwap(address,address,address,uint256,bool)(uint256,uint256)" \
  $VAULT $FROM_TOKEN $TO_TOKEN $AMOUNT false --rpc-url $RPC
```

**IMPORTANT**: The `bool` parameter is `receiveIOU`. Use `false` to include Curve IOU sale proceeds in the output.

Test at the smallest size first to find which routes are open vs revert. Only query larger sizes for open routes.

Depegged tokens (input) are those with depeg > 3 bps (the depegThresholdBps is 9997).
Output tokens must NOT be depegged (depeg < 3 bps).

Token decimals:
- USDC, USDT: 6 decimals → $500 = `500000000` (500 * 10^6)
- GHO, USDS, USDe: 18 decimals → $500 = `500000000000000000000` (500 * 10^18)

**CRITICAL**: For 18-decimal tokens, use `python3 -c "print(SIZE * 10**18)"` to compute amounts.
Do NOT manually concatenate zeros — this is error-prone (e.g. 21 zeros instead of 18 = 1000x error).

### Step 4: Aggregator Quotes

For each **open** Clear route, fetch quotes at all sizes from both aggregators.

**KyberSwap:**
```bash
curl -s -H "User-Agent: Mozilla/5.0" \
  "https://aggregator-api.kyberswap.com/ethereum/api/v1/routes?tokenIn=$FROM&tokenOut=$TO&amountIn=$AMOUNT&saveGas=false&gasInclude=true"
```
Parse: `data.routeSummary.amountOut` and `data.routeSummary.gasUsd`

Add `sleep 0.5` between KyberSwap calls to avoid 403 rate limits.

**CoW Protocol:**
```bash
curl -s -X POST "https://api.cow.fi/mainnet/api/v1/quote" \
  -H "Content-Type: application/json" \
  -d '{"sellToken":"$FROM","buyToken":"$TO","sellAmountBeforeFee":"$AMOUNT","kind":"sell","from":"0x5cB07DCeef724812373251156B46444216d733AB"}'
```
Parse: `quote.buyAmount` (net of fees)

### Step 5: Comparison Table

For each open route, output a table:

```
==============================================================================
  USDT -> USDC
==============================================================================
    Size        Clear    KyberSwap          CoW     Best    Clear vs Best
-------- ------------ ------------ ------------ -------- ---------------
$    500       499.79       499.74       499.61    CLEAR        +$0.05
$  1,000       999.57       999.47       999.33    CLEAR        +$0.10
...
```

### Step 6: Summary

End with a concise summary:

```
OPEN ROUTES: X of Y tested
CLEAR BEST ON: [list routes where Clear wins at all sizes]
CLEAR LOSES ON: [list routes where Clear loses, with reason]
REVERTED: [list routes that revert]
```

## Efficiency Notes

- Run all Clear `cast call` previews in a single bash block (they're independent)
- Batch KyberSwap and CoW calls by route (all sizes for one route, then next route)
- If a route reverts at the smallest size, skip all larger sizes
- All amounts are in raw token units (multiply by 10^decimals)
- All outputs are in 6-decimal USDC (divide by 10^6 for display)

## Example Invocations

- `/clear-rates` — default sizes (500, 1000, 2500, 5000, 10000, 20000)
- `/clear-rates 1000 5000 20000` — custom sizes
- `/clear-rates GHO` — only GHO routes
