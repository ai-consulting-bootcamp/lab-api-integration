# Two brains, zero single point of failure: Multi-Provider News Summarizer

A Python command-line app that fetches news headlines and analyses them with two LLM providers:

- **OpenAI** (`gpt-4o-mini`) writes a 2–3 sentence summary of each article.
- **Cohere** (`command-a-03-2025`) reads that summary and analyses its sentiment.
- **Fallback:** if OpenAI fails, Cohere writes the summary too, so the run still finishes.
- **Cost tracking and rate limiting** for every provider, plus a daily budget check.

> **Provider change:** the original lab uses Anthropic Claude as the second provider. Following the course note [`COHERE-CHANGES.md`](./COHERE-CHANGES.md), **Cohere replaces Anthropic** for the sentiment step and as the fallback. The logic is unchanged.

Lab instructions: [`instructions.md`](./instructions.md) · Grading: [`rubric.md`](./rubric.md) · Reflection and proof: [`lab_proof.md`](./lab_proof.md)

## File map

| File | What it does |
|---|---|
| `config.py` | Loads keys and settings from `.env`, sets the models and rate limits, and stops with a clear error if a key is missing |
| `news_api.py` | Fetches top headlines from NewsAPI, with rate limiting and error handling. Turns `null` fields into `""` |
| `llm_providers.py` | `ask_openai()`, `ask_cohere()`, `ask_with_fallback()`, `CostTracker`, token counting, rate limiting for each provider |
| `summarizer.py` | `NewsSummarizer`: OpenAI summary → Cohere sentiment, with fallback and a report. `AsyncNewsSummarizer`: up to 3 articles at the same time |
| `test_summarizer.py` | 11 unit tests with mocks, so no real API calls and no cost |
| `main.py` | Interactive entry point that asks for the category, the number of articles and sync/async |
| `requirements.txt` | Dependencies (`openai`, `cohere>=5.15.0`, …) |
| `.env.example` | Template for the keys. The real `.env` is ignored by git |
| `evidence/` | Terminal output of every checkpoint run (see below) |
| `COHERE-CHANGES.md` | Course note describing the switch from Anthropic to Cohere |

## Setup

Requires Python 3.10+ (tested on 3.14).

```bash
pip install -r requirements.txt
cp .env.example .env    # then paste your keys into .env
```

Keys you need:
- `OPENAI_API_KEY` from platform.openai.com
- `COHERE_API_KEY`: a free trial key from dashboard.cohere.com/api-keys (20 chat calls per minute, 1,000 per month)
- `NEWS_API_KEY`: free from newsapi.org/register

`config.py` calls `load_dotenv()`, which also finds a `.env` in a parent folder.

## How to run

| Command | Checkpoint |
|---|---|
| `python config.py` | 1: configuration is valid |
| `python news_api.py` | 2: fetches 3 tech headlines |
| `python llm_providers.py` | 3: tests OpenAI, Cohere, the fallback and the cost summary |
| `python summarizer.py` | 4: 2 articles, OpenAI summary → Cohere sentiment |
| `pytest test_summarizer.py -v` | 5: 11 tests pass |
| `python main.py` | 6: interactive app (category, 1–10 articles, async y/n) |

To see the fallback, break the OpenAI key for one run only (your `.env` stays unchanged):

```bash
OPENAI_API_KEY=sk-broken python summarizer.py
```

## Example output

From [`evidence/run_main.txt`](./evidence/run_main.txt) (health, 4 articles, async):

```
Processing 4 articles concurrently...
...
3. Which Cancer Will We Beat Next? - Gizmodo
   SUMMARY:
   The five-year survival rate for cancer has reached 70%, offering optimism that it will continue to improve. ...
   SENTIMENT:
   Overall sentiment: Positive (85% confidence). ... Key emotional tone: Hopeful.
...
COST SUMMARY
Total requests: 8
Total cost: $0.0044
Total tokens: 1,552
```

All evidence files:
- [`evidence/screenshots/pytest_11_passed.png`](./evidence/screenshots/pytest_11_passed.png): screenshot, 11 tests passed
- [`evidence/screenshots/main_app_run.png`](./evidence/screenshots/main_app_run.png): screenshot, end of the `main.py` run with the cost summary
- [`evidence/run_tests.txt`](./evidence/run_tests.txt): earlier pytest text output (10 tests, before the null-bug test was added)
- [`evidence/run_summarizer.txt`](./evidence/run_summarizer.txt): normal run (OpenAI → Cohere)
- [`evidence/run_fallback.txt`](./evidence/run_fallback.txt): OpenAI broken, Cohere does everything
- [`evidence/run_main_bug.txt`](./evidence/run_main_bug.txt): the run that crashed on a `null` article (before the fix)
- [`evidence/run_main.txt`](./evidence/run_main.txt): final run, 4 of 4 articles

## Cost analysis

| Run | Requests | Estimated cost |
|---|---|---|
| `llm_providers.py` self-test | 3 | $0.0006 |
| `summarizer.py`, 2 articles, normal | 4 | $0.0019 |
| `summarizer.py`, 2 articles, **fallback** (Cohere only) | 4 | $0.0048 |
| `main.py`, 4 articles, async | 8 | $0.0044 |

- A normal article costs about **$0.0005–0.001** (1 OpenAI call + 1 Cohere call). At 500 articles a day that is about **$0.25–0.50 a day**, well under the $5 `DAILY_BUDGET`.
- The fallback costs about **2.5× more**, because Cohere Command A ($2.50 / $10 per 1M tokens) is more expensive than gpt-4o-mini ($0.15 / $0.60). That is why OpenAI is the primary.
- **These numbers are estimates.** Tokens are counted with OpenAI's `tiktoken`, even for Cohere. The Cohere price is the production price, but the trial key used here is free.
- Rate limits: Cohere is capped at 20 calls per minute (trial key), so the limiter waits 3 s between Cohere calls. That is the bottleneck at scale, and a production key would be needed.
