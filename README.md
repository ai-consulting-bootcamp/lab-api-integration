# News Summarizer: Two Brains, Zero Single Point of Failure

A Python app that fetches news headlines from NewsAPI, summarizes each article with **OpenAI** (gpt-4o-mini) and analyzes the sentiment of that summary with **Cohere** (Command A). Each step has a fallback provider, API costs are tracked against a daily budget, calls are rate-limited, and articles can be processed one by one (sync) or concurrently (async).

> **Provider change:** the lab suggests Anthropic Claude for sentiment. I used **Cohere** instead (allowed by the lab), because it offers a free trial key.

## How it works

```
NewsAPI ──> article ──> OpenAI: 2-3 sentence summary ──> Cohere: sentiment of the summary ──> report + cost summary
                         (fallback: Cohere)                (fallback: OpenAI)
```

## Project structure

| File | Purpose |
|---|---|
| `config.py` | Loads keys and settings from `.env` / environment variables and validates them |
| `news_api.py` | Fetches top headlines from NewsAPI, with rate limiting and error handling |
| `llm_providers.py` | OpenAI + Cohere clients, fallback logic, thread-safe rate limiters, cost tracker |
| `summarizer.py` | Connects news and LLMs: summary → sentiment → report (sync and async) |
| `main.py` | Interactive app (category, number of articles, sync/async) |
| `test_summarizer.py` | 19 unit tests with mocked APIs (no real API calls) |
| `requirements.txt` | Python dependencies |
| `.env.example` | Template for the `.env` file (no real keys) |
| `.gitignore` | Keeps `.env` and Python cache files out of Git |
| `lab_proof.md` | Entry point for the reviewer: run, evidence, limitation, reflection |
| `pytest_output.txt`, `pytest_passing.png` | Test evidence |
| `main_output.txt`, `main_app_run.png` | Evidence of a full app run |

## Setup

1. Clone the repository and open a terminal in the project folder.
2. Install the dependencies (Python 3.10+):
   ```bash
   pip install -r requirements.txt
   ```
3. Copy `.env.example` to `.env` and add your keys:
   - OpenAI: https://platform.openai.com
   - Cohere (free trial key): https://dashboard.cohere.com/api-keys
   - NewsAPI (free): https://newsapi.org/register
4. Check the configuration:
   ```bash
   python config.py
   ```

## How to run

```bash
python main.py                    # interactive app
python summarizer.py              # quick test: 3 tech articles, sync
python summarizer.py --async      # same, processed concurrently
python -m pytest test_summarizer.py -v   # run the tests
```

**Windows notes:**
- Use `python -m pytest` instead of `pytest`: Windows Smart App Control may block the unsigned `pytest.exe`.
- When saving output to a file, set UTF-8 first, otherwise the ✓ symbols cause a `UnicodeEncodeError`:
  ```bash
  PYTHONUTF8=1 python -u main.py | tee main_output.txt
  ```

## Example output

Run with input: category `business`, `3` articles, async `n` (full output: [main_output.txt](main_output.txt)).

```
1. Trump pressures the Federal Reserve to lower interest rates ahead of its meeting - AP News
   SUMMARY (openai):
   President Donald Trump has urged members of the Federal Reserve's board of governors ...
   SENTIMENT (cohere):
   Overall sentiment: Neutral | Confidence: 95% | Key emotional tone: Informative

COST SUMMARY
Total requests: 6
Total cost: $0.0034
Total tokens: 1,071 (Input: 660, Output: 411)
Processing time: 11.8s
```

## Cost analysis

| Item | Value |
|---|---|
| One run (3 articles, 6 requests) | **$0.0034** (≈ $0.0011 per article) |
| Estimated 500 articles/day | ≈ **$0.57/day**, ≈ $17/month (well under the $5.00 `DAILY_BUDGET`) |
| Share of cost | ≈ 95% Cohere: Command A ($2.50 / $10.00 per 1M tokens) is much more expensive than gpt-4o-mini ($0.15 / $0.60) |

- The numbers are **estimates**: OpenAI tokens are counted with `tiktoken`; Cohere tokens are estimated at 4 characters per token.
- With the Cohere **trial key** the real cost is $0. The tracker shows what the run would cost with a production key.
- **Possible optimization:** use gpt-4o-mini or a smaller Cohere model for sentiment, which would cut the cost by roughly 90%.

## Performance: sync vs async

| Mode | 3 articles |
|---|---|
| Sync | 11.8 s |
| Async (max 3 concurrent) | 11.8 s |

Async ran the OpenAI summaries in parallel, but the Cohere trial key allows only **20 calls per minute**, so the rate limiter spaces Cohere calls 3 seconds apart. The Cohere rate limit is the bottleneck. With a production key (higher limit), async would be faster.