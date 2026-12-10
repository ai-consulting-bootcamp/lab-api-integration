# Multi-Provider News Summarizer — "Two brains, zero single point of failure"

Lab M2.03 (Ironhack AI Consulting & Integration Bootcamp). Lab brief: [`instructions.md`](./instructions.md) · grading: [`rubric.md`](./rubric.md) · **reviewer entry point: [`lab_proof.md`](./lab_proof.md)**

## What it does

1. Fetches top headlines from **NewsAPI** (with rate limiting, timeouts and graceful error handling).
2. **OpenAI (`gpt-4o-mini`)** writes a 2–3 sentence summary of each article.
3. That summary is passed to **Cohere (`command-r-08-2024`)**, which analyses sentiment (LLM → LLM).
4. If OpenAI fails, the app **falls back to Cohere** so the run never depends on one provider.
5. Every call is **cost-tracked** from the provider's real token usage, with a daily budget guard.
6. Optional **async** mode processes up to 3 articles concurrently (`asyncio.Semaphore` + `gather`).

> **Provider note:** the brief names OpenAI + Anthropic. The lab explicitly allows Cohere as a free alternative, so Cohere (free trial key) replaces Anthropic as the second provider. The architecture is unchanged: two independent providers, chaining and fallback.

## Setup

Requires Python 3.9+ (tested on 3.9.6).

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env   # then fill in your own keys
```

Keys needed (all free tiers work): `OPENAI_API_KEY`, `COHERE_API_KEY` ([dashboard.cohere.com](https://dashboard.cohere.com/api-keys)), `NEWS_API_KEY` ([newsapi.org](https://newsapi.org/register)). `.env` is git-ignored and never committed.

## How to run

```bash
python config.py              # Checkpoint 1: validates configuration
python news_api.py            # Checkpoint 2: fetches 3 tech headlines
python llm_providers.py       # Checkpoint 3: tests OpenAI, Cohere, fallback, cost tracking
python summarizer.py          # Checkpoint 4: 2 articles, sync
python summarizer.py --async  # Optional: 5 articles, concurrent
python -m pytest test_summarizer.py -v   # Checkpoint 5: 11 unit tests (no real API calls)
python main.py                # Checkpoint 6: interactive app
```

Use `python -m pytest` (not bare `pytest`) so the tests run inside the virtual environment.

## Example output

From [`proof/main_run_output.txt`](./proof/main_run_output.txt) (`python main.py` → `technology`, `4`, `n`):

```
1. EXCLUSIVE: Injustice 3 Story Synopsis Reveals First Game Details - Insider Gaming
   SUMMARY:
   Insider Gaming has revealed the first details and story synopsis for the anticipated Injustice 3,
   along with exclusive screenshots. The game is expected to be showcased at The Game Awards 2026, ...
   SENTIMENT:
   Overall Sentiment: Positive / Confidence: 95% / Key Emotional Tone: Excitement

COST SUMMARY
Total requests: 8
Total cost: $0.0004
Total tokens: 1,384  (Input: 891, Output: 493)
Average cost per request: $0.000054
```

## Cost analysis

| Run | Articles | Requests | Tokens | Cost (USD) |
|---|---|---|---|---|
| `main.py` sync ([output](./proof/main_run_output.txt)) | 4 | 8 | 1,384 | $0.0004 |
| `main.py` async ([output](./proof/main_async_run_output.txt)) | 5 | 10 | 1,682 | $0.0005 |

- Each article costs 2 calls (one summary, one sentiment), about **$0.0001 per article**, or about $0.10 per 1,000 articles at list prices.
- Both models are priced at $0.15 / $0.60 per million input/output tokens (`PRICING` in `llm_providers.py`). The Cohere trial key is actually free; it is tracked at list price so the numbers reflect production cost.
- Token counts come from each API's `usage` field (tiktoken estimate only as a fallback).
- `DAILY_BUDGET` (default $5.00) raises an error when exceeded and warns at 90%.
- Optimisation ideas: cache summaries of identical articles, batch short articles into one prompt, ask for structured (JSON) sentiment to cut output tokens.

## File map

| File | Purpose |
|---|---|
| `config.py` | Loads `.env`, central settings (models, retries, timeouts, RPM limits, budget), fails fast on missing keys |
| `news_api.py` | NewsAPI client: rate limiting, timeout, `raise_for_status`, returns `[]` on network errors |
| `llm_providers.py` | `CostTracker`, `count_tokens`, `LLMProviders` (OpenAI + Cohere, per-provider rate limits, `ask_with_fallback`) |
| `summarizer.py` | `NewsSummarizer` (OpenAI summary → Cohere sentiment, report) and `AsyncNewsSummarizer` (concurrent) |
| `test_summarizer.py` | 11 pytest unit tests with `unittest.mock`: cost, tokens, news fetch + network error, both providers, fallback, LLM chaining |
| `main.py` | Interactive entry point (category, article count, async y/n) |
| `requirements.txt` | Dependencies |
| `.env.example` | Key/config template (no real keys) |
| `.gitignore` | Keeps `.env`, `.venv`, caches out of git |
| `lab_proof.md` | Reflection paragraph + CFU evidence (start here) |
| `proof/` | Captured text outputs of pytest and the main app runs |
| `instructions.md`, `rubric.md` | Original lab brief and grading rubric |
