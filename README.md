
# News Summarizer: Two Brains, Zero Single Point of Failure

Fetches top headlines from NewsAPI, summarizes each article with **OpenAI**, and analyzes sentiment with **Cohere**. If OpenAI fails, Cohere writes the summary instead. Every call is cost-tracked and rate-limited.

## Setup

```bash
pip install -r requirements.txt
cp .env.example .env      # then put your real keys in .env (never commit it)
```

Keys needed: `OPENAI_API_KEY`, `COHERE_API_KEY` (free trial key works), `NEWS_API_KEY`.

## Run

```bash
python main.py
```

It asks for a category (technology/business/health/general), the number of articles (1-10), and whether to use async processing (y/n).

## Tests

```bash
pytest -v
```

29 tests, no real API calls (all providers are mocked): config, cost tracker, token counting, NewsAPI, providers, fallback, summarizer, async.

## Example output (3 technology articles, sync)

```
Processing: EXCLUSIVE: Injustice 3 Story Synopsis Reveals First Game Det...
  → Summarizing with OpenAI...
  ✓ Summary generated
  → Analyzing sentiment with Cohere...
  ✓ Sentiment analyzed
...
COST SUMMARY
Total requests: 6
Total cost: $0.0002
Total tokens: 1,139
  Input: 696
  Output: 443
Average cost per request: $0.000025
Daily budget: $5.00
```

Full run: `run_output.txt`.

## Fallback

If OpenAI fails, the summary falls back to Cohere. Proof: running with a wrong model name, `OPENAI_MODEL=not-a-real-model python main.py`, gives an OpenAI 404, then "Falling back to Cohere for summary...", and the report is still produced (`fallback_output.txt`).

## Cost analysis

| Item | Value |
|---|---|
| Requests per article | 2 (1 OpenAI summary + 1 Cohere sentiment) |
| Measured, 3 articles | 6 requests, 1,139 tokens, about $0.00015 |
| Cost per article | about $0.00005 |
| 500 articles/day | about $0.025/day, about $0.75/month |
| Daily budget guard | $5.00 (`BudgetExceededError` stops processing; warning at 90%) |

OpenAI (`gpt-4o-mini`) costs $0.15 per 1M input and $0.60 per 1M output tokens. Cohere is $0 on a trial key, but the trial key is limited to 20 requests per minute and 1,000 calls per month, and it is not for commercial use. A production setup needs a paid Cohere key. The cost is then higher than the numbers above.

## Rate limits and reliability

- Minimum interval between calls per provider (OpenAI 500 RPM, Cohere 20 RPM, NewsAPI 100 RPM).
- SDK retries (`MAX_RETRIES=3`) and a 30 s timeout.
- NewsAPI `null` fields are handled; a failed article is skipped, not fatal.

## Files

| File | Purpose |
|---|---|
| `config.py` | Reads `.env`, validates keys, limits and budget |
| `news_api.py` | Fetches headlines |
| `llm_providers.py` | OpenAI and Cohere wrappers, fallback, cost tracker |
| `summarizer.py` | Summary + sentiment pipeline (sync and async) |
| `main.py` | Interactive entry point |
| `test_summarizer.py` | 29 tests |
| `.env.example` | Template with fake values |
| `lab_proof.md` | Lab proof |
| `*_output.txt` | Saved runs (tests, 3-article sync, async, fallback, single article) |
