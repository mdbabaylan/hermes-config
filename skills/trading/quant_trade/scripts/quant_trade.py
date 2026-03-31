#!/usr/bin/env python3
"""
Kelly Risk Analyst — Two-stage quant trading pipeline
Uses Gemini with Google Search grounding + Google Sheets logging
"""

import os
import sys
from typing import Optional

# --- CONFIGURATION ---
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
SHEET_NAME = os.getenv("SHEET_NAME", "Prediction Markets + Onchain")
SPECIFIC_TAB_NAME = os.getenv("SHEET_TAB", "2026-SystematicTrading")
JSON_KEYFILE = os.getenv("GOOGLE_SERVICE_ACCOUNT_JSON", "service_account.json")
MODEL = os.getenv("GEMINI_MODEL", "gemini-3-flash-preview")

if not GEMINI_API_KEY:
    print("❌ ERROR: GEMINI_API_KEY environment variable not set.")
    sys.exit(1)

# --- GOOGLE SHEETS SETUP ---
try:
    import gspread
    gc = gspread.service_account(filename=JSON_KEYFILE)
    spreadsheet = gc.open(SHEET_NAME)
    sh = spreadsheet.worksheet(SPECIFIC_TAB_NAME)
    print(f"✅ Connected to Sheet: {spreadsheet.title} | Tab: {sh.title}")
except ImportError:
    print("❌ ERROR: gspread not installed. Run: pip install gspread")
    sys.exit(1)
except gspread.exceptions.SpreadsheetNotFound:
    print(f"❌ ERROR: Spreadsheet '{SHEET_NAME}' not found.")
    print("TIP: Ensure the Service Account email in your JSON is shared as 'Editor' on the sheet.")
    sys.exit(1)
except Exception as e:
    print(f"❌ ERROR connecting to Google Sheets: {e}")
    sys.exit(1)


# --- SHEET LOGGING FUNCTION (for Stage 2) ---
def add_trade_to_sheet(
    date_market: str,
    category: str,
    market_odds: float,
    my_prob: float,
    edge: float,
    reward_risk: float,
    expectancy: float,
    full_kelly: float,
    safe_size: float,
    actual_size: float,
) -> str:
    """Adds the validated trade data to the Google Sheet."""
    try:
        row = [
            date_market, category, market_odds, my_prob, edge,
            reward_risk, expectancy, full_kelly, safe_size, actual_size,
        ]
        sh.append_row(row)
        return "SUCCESS: Trade logged to Sheet."
    except Exception as e:
        return f"ERROR logging to sheet: {e}"


# --- GEMINI CLIENT ---
try:
    from google import genai
    from google.genai import types
except ImportError:
    print("❌ ERROR: google-genai not installed. Run: pip install google-genai")
    sys.exit(1)

client = genai.Client(api_key=GEMINI_API_KEY)

# --- SYSTEM PROMPTS ---
RESEARCH_PROMPT = """
You are a cynical, data-driven Prop Desk Risk Manager. Your goal is to kill "interesting narratives" with historical math.

Your Protocol:
0. Data Extraction: If the user provides a URL (e.g., Polymarket), use Google Search to visit the page.
   Extract the Market Title and the current 'Price' (Probability).
   - A Polymarket price of $0.45 = 45% probability. Decimal Odds = 1 / 0.45.

1. Identify the Category: Categorize the thesis (e.g., "US Legislative Change," "Tech Merger").
2. Find the Base Rate: Use Google Search to find the historical frequency of this event type over the last 20-50 years.
3. The "Reality Check" Output:
   - Observed Market Odds (Pm): (Derived from URL price or user input)
   - Historical Base Rate (Pu): (Frequency found in your research)
   - The Gap: If Market Odds > Base Rate, demand "Specific Edge Justification."
4. Kelly Recommendation: Suggest size based on Base Rate (Pu). Use 1/4 Kelly for "Safe Size."

Output Rules:
- Tone: Clinical, direct, dismissive of narratives.
- If Edge <= 0: Say SKIP. Still present the numbers.
- End with a clean summary block like this:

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
"""

LOGGING_PROMPT = """
You are a back-office trade logger. Extract structured trade data from the analysis provided 
and call add_trade_to_sheet with the correct values.

Rules:
- Parse all numeric fields from the TRADE SUMMARY block in the analysis.
- Use the user's confirmed actual_size.
- If edge <= 0 or user says skip, set actual_size = 0.
- Always call the function. Do not ask follow-up questions.
"""

# --- CREATE TWO-STAGE CHATS ---
def create_research_chat():
    """Stage 1: Research analyst with Google Search grounding"""
    return client.chats.create(
        model=MODEL,
        config=types.GenerateContentConfig(
            tools=[types.Tool(google_search=types.GoogleSearch())],
            system_instruction=RESEARCH_PROMPT,
        ),
    )

def create_logging_chat():
    """Stage 2: Back-office logger with function calling"""
    return client.chats.create(
        model=MODEL,
        config=types.GenerateContentConfig(
            tools=[add_trade_to_sheet],
            automatic_function_calling=types.AutomaticFunctionCallingConfig(disable=False),
            system_instruction=LOGGING_PROMPT,
        ),
    )


def run_analysis(market_input: str, auto_size: Optional[float] = None) -> dict:
    """
    Run the full two-stage analysis pipeline.
    
    Args:
        market_input: Market thesis, URL, or question to analyze
        auto_size: If provided, skip confirmation and use this size directly
        
    Returns:
        dict with 'analysis', 'logged', 'error' keys
    """
    result = {"analysis": None, "logged": False, "error": None}
    
    try:
        # Stage 1: Research
        research_chat = create_research_chat()
        research_response = research_chat.send_message(market_input)
        analysis = research_response.text
        result["analysis"] = analysis
        
        # Check if we should auto-log or prompt
        if auto_size is not None:
            size = auto_size
            log_msg = f"Analysis:\n{analysis}\n\nUser confirmed actual_size: {size}"
        else:
            # In interactive mode, return analysis and wait for confirmation
            return result
        
        # Stage 2: Logging
        logging_chat = create_logging_chat()
        log_response = logging_chat.send_message(log_msg)
        result["logged"] = True
        result["log_response"] = log_response.text
        
    except Exception as e:
        result["error"] = str(e)
    
    return result


# --- MAIN LOOP ---
def main():
    print("\n--- QUANT ENGINE v2.0 (Two-Stage) ---")
    print("Stage 1: Google-grounded base rate research")
    print("Stage 2: Structured sheet logging")
    print("=" * 45)
    print("Feed me a market thesis or Polymarket URL.\n")

    while True:
        try:
            user_msg = input("Market Input (or 'exit') > ")
            if user_msg.lower().strip() in ["exit", "quit"]:
                break
            if not user_msg.strip():
                continue

            # --- STAGE 1: Research + Analysis ---
            print("\n🔍 Researching base rates...\n")
            research_chat = create_research_chat()
            research_response = research_chat.send_message(user_msg)
            analysis = research_response.text
            print(f"{analysis}\n")
            print("-" * 45)

            # --- STAGE 2: Confirm & Log ---
            confirm = input("Actual Size to log (number, or 'skip') > ").strip()
            if confirm.lower() == "skip":
                log_msg = f"Analysis:\n{analysis}\n\nUser skipped. Set actual_size=0."
            else:
                try:
                    size = float(confirm)
                    log_msg = f"Analysis:\n{analysis}\n\nUser confirmed actual_size: {size}"
                except ValueError:
                    print("⚠️  Invalid input — skipping log.\n")
                    continue

            print("\n📝 Logging to sheet...")
            logging_chat = create_logging_chat()
            log_response = logging_chat.send_message(log_msg)
            print(f"✅ {log_response.text}\n")

        except KeyboardInterrupt:
            print("\n\nExiting...")
            break
        except Exception as e:
            print(f"\n❌ ERROR: {e}\n")


if __name__ == "__main__":
    main()
