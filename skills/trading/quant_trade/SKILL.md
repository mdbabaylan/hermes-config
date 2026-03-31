---
name: quant_trade
description: Two-stage quant trading analyst using Gemini with Google Search grounding for base rate research, Kelly criterion sizing, and Google Sheets logging. Spawn this subagent to analyze prediction market trades with historical data and log them to your trading sheet.
version: 1.0.0
author: Mark Babaylan
license: MIT
tags: [trading, prediction-markets, kelly-criterion, base-rates, gemini, google-sheets]
requires:
  - GEMINI_API_KEY
  - GOOGLE_SERVICE_ACCOUNT_JSON (path to service account key file)
---

# quant_trade — Kelly Criterion Trading Subagent

A two-stage AI pipeline for systematic prediction market trading. 

**Stage 1 (Research):** Cynical risk manager persona researches base rates and calculates Kelly sizing  
**Stage 2 (Logging):** Structured trade logging to Google Sheets

## Quick Start

```bash
# Run standalone
python ~/.hermes/skills/trading/quant_trade/scripts/quant_trade.py

# Or spawn as subagent via Hermes
```

## Prerequisites

1. **Gemini API key** — set `GEMINI_API_KEY` in your environment
2. **Google Service Account** — download JSON key, set `GOOGLE_SERVICE_ACCOUNT_JSON` path
3. **Google Sheet shared** — share your sheet with the service account email (as Editor)

Default sheet: `Prediction Markets + Onchain` / tab: `2026-SystematicTrading`

## Usage as Subagent

Spawn this agent with:
- `market_input`: The market thesis, URL (Polymarket), or question to analyze
- `actual_size`: (optional) Confirm trade size, or "skip" to log with size=0

The agent will:
1. Research base rates using Google Search grounding
2. Calculate edge, reward/risk, expectancy, Kelly sizing
3. Log to Google Sheets if confirmed

## Output Format

```
TRADE SUMMARY:
- Date/Market: [date - market name]
- Category: [category]
- Market Odds: [decimal]
- My Prob: [decimal]
- Edge: [decimal]
- Reward/Risk: [decimal]
- Expectancy: [decimal]
- Full Kelly: [decimal]
- Safe Size (1/4 Kelly): [decimal]
- Recommended: [SKIP or size]
```

## Configuration

Environment variables:
- `GEMINI_API_KEY` — Required. Google AI Studio API key
- `GOOGLE_SERVICE_ACCOUNT_JSON` — Path to service account JSON (default: `service_account.json`)
- `SHEET_NAME` — Google Sheet name (default: `Prediction Markets + Onchain`)
- `SHEET_TAB` — Tab/worksheet name (default: `2026-SystematicTrading`)
- `GEMINI_MODEL` — Model version (default: `gemini-3-flash-preview`)

## Architecture

```
┌─────────────────┐     ┌─────────────────┐     ┌─────────────────┐
│   User Input    │────▶│ Stage 1: Gemini │────▶│ Stage 2: Gemini │
│  (market URL    │     │ + Google Search │     │ + Function Call │
│   or thesis)    │     │   (grounding)   │     │  (log to sheet) │
└─────────────────┘     └─────────────────┘     └─────────────────┘
                               │                         │
                               ▼                         ▼
                        Research base rates         Write to Google
                        Calculate Kelly            Sheets row
                        Output TRADE SUMMARY
```

## Example Session

```
--- QUANT ENGINE v2.0 (Two-Stage) ---
Stage 1: Google-grounded base rate research
Stage 2: Structured sheet logging

Feed me a market thesis or Polymarket URL.

Market Input (or 'exit') > https://polymarket.com/event/...

🔍 Researching base rates...

[Analysis output with TRADE SUMMARY block]

Actual Size to log (number, or 'skip') > 500

📝 Logging to sheet...
✅ SUCCESS: Trade logged to Sheet.
```

## Model Notes

- Uses `gemini-3-flash-preview` by default (optimal speed/intelligence balance)
- Google Search grounding provides fresh market data + historical base rates
- Function calling handles structured extraction to Sheets

## Troubleshooting

**"Spreadsheet not found"** → Share the sheet with your service account email (ends with `@...gserviceaccount.com`)

**"API key invalid"** → Check `GEMINI_API_KEY` is set and has Gemini API access

**Empty research results** → The model may fail to fetch URLs directly. Try providing the market thesis in text form.

## Files

- `SKILL.md` — This file
- `scripts/quant_trade.py` — Main runnable script
