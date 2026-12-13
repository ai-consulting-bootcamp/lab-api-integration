# Multi-Provider News Summarizer (OpenAI + Cohere)

## What it does
The program fetches the top news headlines for a category you choose (for example, technology) from NewsAPI. For each article it returns a short **summary**, a **sentiment analysis** (positive / negative / neutral, with confidence and tone), and the name of the provider that did each job. At the end it prints a **cost summary**.

It uses two LLM providers ("two brains"):
- **OpenAI** (`gpt-4o-mini`) writes a 2-3 sentence summary of the article.
- **Cohere** (`command-r7b-12-2024`) reads that summary and analyzes its sentiment.

**Fallback:** each provider backs up the other. If OpenAI fails, Cohere writes the summary; if Cohere fails, OpenAI analyzes the sentiment. If both fail, the article is skipped with a clear error and the rest continue.

The program also waits between calls so it stays under each API's rate limit, and it tracks the cost of every call against a daily budget.

**Why Cohere instead of Anthropic:** I chose Cohere to keep this lab separate from my personal Anthropic account. The lab instructions allow another provider, and Cohere offers a free trial key.

## Setup
1. Clone the repository and go into the folder:
   ```bash
   git clone https://github.com/bilynprojectskills/lab-api-integration.git
   cd lab-api-integration
   ```
2. Install the packages (Python 3.10+):
   ```bash
   pip install -r requirements.txt
   ```
3. Copy `.env.example` to `.env` and add your own keys:
   - `OPENAI_API_KEY`: platform.openai.com → API keys (needs a little credit)
   - `COHERE_API_KEY`: dashboard.cohere.com → API Keys (free trial key)
   - `NEWS_API_KEY`: newsapi.org → Get API Key (free)

   `.env` is listed in `.gitignore`, so your keys are never uploaded.
4. **Windows + conda only:** if you get `FileNotFoundError` from `ssl.create_default_context`, conda has set `SSL_CERT_FILE` to a certificate file that does not exist. Clear it in the terminal before running:
   ```bash
   unset SSL_CERT_FILE SSL_CERT_DIR
   ```

## How to run
Each module can be tested on its own, from the smallest piece to the full app:

| Command | What it checks |
|---|---|
| `python config.py` | all 3 keys are loaded from `.env` |
| `python news_api.py` | fetches 3 technology headlines |
| `python llm_providers.py` | both providers answer, fallback works, cost is tracked |
| `python summarizer.py` | full pipeline on 2 articles + report |
| `python main.py` | interactive app: choose a category and 1-10 articles |
| `python -m pytest test_summarizer.py -v` | 12 unit tests, no real API calls (mocks) |

## Example output
Part of a real `python main.py` run (technology, 3 articles):

```text
3. Naughty Dog Veteran on GTA 6: 'They're Skating to Where We've Been for a Very Long Time' - Polygon.com
   Source: Polygon | Published: 2026-12-12T16:00:17Z

   SUMMARY (openai):
   A veteran from Naughty Dog draws a connection between his new studio's debut game, Crossfire,
   and the anticipated Grand Theft Auto 6, suggesting that the latter is drawing inspiration from
   established gaming trends. ...

   SENTIMENT (cohere):
   **Overall Sentiment:** Neutral
   **Confidence:** 80%

COST SUMMARY
Total requests: 6
Total cost: $0.000216
Total tokens: 1075
  Input: 697
  Output: 378
Average cost per request: $0.000036

✓ Done: processed 3 of 3 articles.
```

Screenshots:
- Main app run: ![Main app run](screenshots/main_app_run.png)
- Tests passing: ![pytest passed](screenshots/pytest_passed.png)

## Cost analysis
Token counts come from each API's own `usage` data, not from an estimate. Prices are list prices per 1 million tokens: `gpt-4o-mini` $0.15 input / $0.60 output; `command-r7b` $0.0375 input / $0.15 output.

| | Value |
|---|---|
| Real run | 3 articles = 6 requests = 1,075 tokens = **$0.000216** |
| Cost per article (2 calls) | $0.000216 ÷ 3 = **$0.000072** |
| Scenario: 500 articles/day | 500 × $0.000072 = **about $0.036 per day** (about $1.08 per month) |
| Daily budget (`DAILY_BUDGET`) | $5.00, so the scenario uses under 1% |

**Limits to watch:**
- The Cohere **trial** key is free but allows about 1,000 calls per month. 500 articles a day needs 500 Cohere calls a day, so production would need a paid Cohere key.
- With the rate limits in `config.py` (Cohere 20 requests per minute), 500 articles take at least 25 minutes when processed one by one.

**How to make it cheaper:**
- Cache results so the same article is never processed twice. Top headlines repeat across runs.
- Send only the title and description, which uses fewer input tokens.

## Project files
| File | What it does |
|---|---|
| `config.py` | loads settings and keys from `.env`; stops with a clear message if a key is missing |
| `news_api.py` | fetches top headlines from NewsAPI, with rate limiting and error handling |
| `llm_providers.py` | OpenAI + Cohere clients, cost tracker, budget check, rate limiting, fallback |
| `summarizer.py` | chains the two brains: OpenAI summary → Cohere sentiment; builds the report |
| `main.py` | interactive app (category + number of articles) |
| `test_summarizer.py` | 12 unit tests: configuration, cost, provider errors and fallback, news API errors, summarizer output |
| `requirements.txt` | Python packages to install |
| `.env.example` | template for `.env` with no real keys |
| `.gitignore` | keeps `.env`, caches and logs out of Git |
| `screenshots/` | proof: tests passing and a main app run |
| `lab_proof.md` | reflection and evidence for the reviewer (start here) |
