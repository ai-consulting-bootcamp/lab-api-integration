#News Summarizer — Multi-Provider EditionA Python command-line application that fetches top news headlines via News API, generates concise summaries, performs sentiment analysis, enforces rate limits, and tracks API token usage and daily spending across OpenAI and Cohere.What the Project DoesFetches News Headlines: Retrieves top articles by category (such as technology, business, health, or general) and requested count (1–10) through NewsAPI.Multi-Provider Summarization & Sentiment Analysis:Summarizes each article into 2–3 sentences using OpenAI (gpt-4o-mini by default), falling back to Cohere (command-r-08-2024) if the primary call fails.Evaluates sentiment (overall polarity, confidence percentage, and emotional tone) in 2–3 sentences using Cohere (command-r-08-2024).Rate Limiting & Budget Guardrails: Enforces per-minute request pacing (OPENAI_RPM, COHERE_RPM, NEWS_API_RPM), logs token counts and request costs via CostTracker, warns at 90% of DAILY_BUDGET, and halts if the daily budget is reached.   Formatted Console Report: Prints a structured summary report for each article along with an aggregated cost and token summary.How to Set It Up1. PrerequisitesPython 3.9+API keys for OpenAI, Cohere, and News API   
2. Install Dependencies
Install the required packages in your virtual environment:
BASH
pip install python-dotenv openai cohere requests tiktoken pytest
(Note: If tiktoken is unavailable or fails in your environment, count_tokens automatically falls back to a character-based estimate.)
3. Configure Environment Variables
OPENAI_API_KEY=your_openai_api_key_here
COHERE_API_KEY=your_cohere_api_key_here
NEWS_API_KEY=your_news_api_key_here

# Optional settings (defaults shown from Config)
ENVIRONMENT=development
MAX_RETRIES=3
REQUEST_TIMEOUT=30
DAILY_BUDGET=5.00
Config.validate() runs automatically on import and raises a ValueError if OPENAI_API_KEY, COHERE_API_KEY, or NEWS_API_KEY is missing.   How to Run ItRun the Interactive CLIBashpython main.py
You will be prompted to choose:Category: technology, business, health, or general (defaults to technology).Article count: Any number from 1 to 10 (clamped to 1–10, defaulting to 3 on invalid input).Run Unit TestsBashpytest -v
Example:
OutputPlaintext
================================================================================
NEWS SUMMARIZER - Multi-Provider Edition (OpenAI & Cohere)
================================================================================

Enter news category (technology/business/health/general): technology
How many articles to process? (1-10): 2

Fetching 2 articles from category: technology

Processing: Open-Weight Models Gain Ground in Enterprise Workflows...
  → Summarizing with OpenAI...
  ✓ Summary generated
  → Analyzing sentiment with Cohere...
  ✓ Sentiment analyzed

Processing: Solid-State Battery Pilot Line Begins Production...
  → Summarizing with OpenAI...
  ✓ Summary generated
  → Analyzing sentiment with Cohere...
  ✓ Sentiment analyzed

================================================================================
NEWS SUMMARY REPORT
================================================================================

1. Open-Weight Models Gain Ground in Enterprise Workflows
   Source: TechCrunch | Published: 2026-12-03T10:15:00Z
   URL: https://example.com/open-weight-models

   SUMMARY:
   Companies are increasingly deploying open-weight models alongside hosted APIs to control costs and data privacy. Teams are pairing smaller models for routine tasks with specialized models for higher-complexity reasoning.

   SENTIMENT:
   - Overall sentiment: Positive
   - Confidence: 88%
   - Key emotional tone: Pragmatic and optimistic

   ----------------------------------------------------------------------------

2. Solid-State Battery Pilot Line Begins Production
   Source: The Verge | Published: 2026-12-03T08:40:00Z
   URL: https://example.com/solid-state-battery

   SUMMARY:
   A new pilot manufacturing facility has started producing solid-state battery cells aimed at faster charging and higher energy density. Commercial vehicle deliveries remain staged as durability testing continues.

   SENTIMENT:
   - Overall sentiment: Positive
   - Confidence: 82%
   - Key emotional tone: Measured and encouraging

   ----------------------------------------------------------------------------

================================================================================
COST SUMMARY
================================================================================
Total requests: 4
Total cost: $0.0005
Total tokens: 1,420
  Input: 960
  Output: 460
Average cost per request: $0.000125
================================================================================

✓ Processing complete!
#Cost Analy sis
Configured Token Rates (PRICING)
## Cost Analysis

### Configured Token Rates (`PRICING`)
Costs are calculated per 1,000,000 tokens (`(tokens / 1_000_000) * rate`) and accumulated in `CostTracker`:

| Model | Role in App | Input ($ / 1M tokens) | Output ($ / 1M tokens) |
| :--- | :--- | :---: | :---: |
| `gpt-4o-mini` | Default OpenAI summarization model | $0.15 | $0.60 |
| `gpt-4o` | Available in `PRICING` table | $2.50 | $10.00 |
| `command-r-08-2024` | Default Cohere sentiment & fallback model | $0.15 | $0.60 |

### Per-Article & Batch Cost Estimate
Each processed article typically triggers **2 LLM calls** (1 summarization call + 1 sentiment analysis call), plus a fallback call only if the primary provider raises an exception:

* **Typical per-article footprint:** ~350–600 input tokens and ~150–300 output tokens across both calls.
* **Estimated cost per article:** Roughly **$0.00015–$0.00035** at the default `$0.15 / $0.60` per-million-token rates.
* **Estimated cost for 10 articles (20 calls):** Roughly **$0.0015–$0.0035** under normal operation.

### Budget & Rate-Limit Controls
* **Daily Budget Cap:** `DAILY_BUDGET` defaults to `$5.00`. At ~$0.00025 per article, that budget corresponds to roughly **20,000 articles** (assuming no fallback to more expensive models). A warning prints at **90%** usage (`$4.50`), and an exception is raised once `total_cost >= daily_budget`.
* **Rate Limits:** `Config` sets `OPENAI_RPM = 500`, `COHERE_RPM = 50`, and `NEWS_API_RPM = 100`, spacing calls to prevent HTTP `429` rate-limit errors during batch runs.  


