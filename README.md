# Two brains, zero single point of failure: Multi-Provider News Summarizer

A Python app that fetches news headlines, summarizes each article with **OpenAI**, and passes that summary to **Anthropic Claude** for sentiment analysis. Each step falls back to the other provider if one fails, every call is costed from the providers' exact token counts, and a daily budget stops the run before it overspends.

Lab M2.03, Ironhack AI Consulting & Integrations bootcamp. Lab instructions: [`instructions.md`](./instructions.md). Grading: [`rubric.md`](./rubric.md). **Reviewer entry point: [`lab_proof.md`](./lab_proof.md).**

## How it works

```
NewsAPI ──► article ──► SUMMARY   (OpenAI gpt-4o-mini, Claude as backup)
                            │
                            ▼  the summary is the input of the second LLM
                        SENTIMENT (Claude Haiku 5.5, OpenAI as backup)
                            │
                            ▼
                  report + cost per provider
```

- **Fallback in both directions:** neither provider is a single point of failure.
- **Exact cost tracking:** tokens come from `response.usage`, not estimates.
- **Budget guard:** checked before every call. When the budget is used up, the batch stops and does not fall back (the backup provider would only spend more).
- **Rate limiting:** a minimum interval between calls per provider, plus the SDKs' built-in retries with exponential backoff (`MAX_RETRIES` from `.env`).
- **Async (optional):** up to 3 articles processed at the same time.

## File map

| File / folder | What it does |
|---|---|
| `config.py` | Reads `.env`, converts values to numbers, validates that the 3 API keys exist. Models and rate limits live here. |
| `news_api.py` | Fetches top headlines from NewsAPI and returns clean article dictionaries. Rate limited, errors return `[]`. |
| `llm_providers.py` | OpenAI + Anthropic clients, `CostTracker`, `BudgetExceededError`, rate limiters, `ask_with_fallback`. |
| `summarizer.py` | The pipeline (summary → sentiment), report generation, and `AsyncNewsSummarizer`. |
| `main.py` | Interactive entry point: category, number of articles, sync/async. |
| `test_summarizer.py` | 23 unit tests with mocked providers (no real API calls, no cost). |
| `requirements.txt` | Python dependencies. |
| `.env.example` | Template of the required environment variables (no real keys). |
| `.gitignore` | Keeps `.env`, caches and editor settings out of Git. |
| `evidence/` | Terminal outputs of every checkpoint (used instead of screenshots). |
| `lab_proof.md` | Reviewer entry point: run, evidence, output, limitation, reflection. |

## Setup

Requirements: Python 3.10+ (developed on 3.11), an OpenAI key, an Anthropic key, and a free NewsAPI key ([newsapi.org](https://newsapi.org)).

```bash
git clone https://github.com/mariana-malpartida/lab-api-integration.git
cd lab-api-integration
pip install -r requirements.txt
cp .env.example .env        # then paste your real keys into .env
python config.py            # ✓ Configuration validated for development environment
```

Never commit `.env`. It's already listed in `.gitignore`.

## How to run

```bash
python main.py                  # interactive: category, 1-10 articles, async y/n
pytest test_summarizer.py -v    # unit tests, no API cost
```

Each module can also be run on its own: `python news_api.py`, `python llm_providers.py`, `python summarizer.py`.

## Example output

From [`evidence/06_main_app_5_articles_async.txt`](./evidence/06_main_app_5_articles_async.txt) (technology, 5 articles, async):

```
2. Critical ASP.NET NemesIIS Flaw Draws Exploitation Attempts Just Hours After Disclosure - The Hacker News
   SUMMARY (openai):
   A critical vulnerability in ASP.NET, identified as CVE-2026-142748, was reported to have attracted
   126 attempts at exploitation within just 24 hours of its disclosure. Despite the high number of
   attempts, there have been no confirmed cases of successful exploitation so far.

   SENTIMENT (anthropic):
   Overall sentiment: Negative (leaning concerned), with a mitigating note.
   Confidence: 80%
...
COST SUMMARY
Total requests: 10
Total cost: $0.000643
  openai: 5 requests, $0.000277
  anthropic: 5 requests, $0.000366

⏱️  5/5 articles processed in 7.8 seconds (async, max 3 at a time)
```

## Cost analysis

Prices used (USD per 1M tokens): gpt-4o-mini $0.15 input / $0.60 output; Claude Haiku 5.5 $0.10 input / $0.50 output ([Claude pricing](https://platform.claude.com/docs/en/about-claude/pricing), checked 2026-12-10).

| Run | Requests | Tokens | Cost |
|---|---|---|---|
| `llm_providers.py` test | 3 | 159 | $0.000065 |
| `summarizer.py`, 2 articles | 4 | 943 | $0.000251 |
| `main.py`, 5 articles | 10 | 2,359 | $0.000643 |

- **Per article:** about **$0.00013** (one summary + one sentiment call).
- **At the scenario's volume (500 articles/day):** about **$0.064/day, or $1.93/month** in LLM costs.
- **Cheaper per token is not always cheaper per call.** Haiku 5.5 has lower prices than gpt-4o-mini, but Anthropic cost more in every run ($0.000366 vs $0.000277 for 5 articles). The sentiment answers were longer, and each provider counts tokens with its own tokenizer. Comparing real runs matters more than comparing price lists.
- **The real cost driver in production is the news source, not the LLMs.** NewsAPI's free plan is development-only. Its first paid plan is $449/month, far more than the ~$2/month of LLM calls, so a production version should compare cheaper news APIs.
- **Optimizations already applied:** article content truncated to 500 characters, cheapest suitable model for each task, `max_tokens` cap on Claude, budget checked before each call.

## Changes from the lab template

| Change | Why |
|---|---|
| `claude-3-5-sonnet-20241022` → `claude-haiku-5-5` | The template model is retired. Haiku is current, the cheapest Claude model, and enough for sentiment. |
| NewsAPI key sent in the `X-Api-Key` header instead of the URL | On errors, `requests` prints the full URL, which would expose the key in the terminal and in evidence files. |
| `article.get(x) or ""` instead of `.get(x, "")` | NewsAPI sends `null` fields; `None` would crash the summarizer. `[Removed]` articles are skipped. |
| Exact tokens from `response.usage` instead of `tiktoken` | Exact billing data; `tiktoken` doesn't know Claude's tokenizer. |
| Budget checked before each call, and `BudgetExceededError` | The template only checked after (the call was already paid), and a budget error triggered a fallback that spent more. |
| Fallback for sentiment too (Claude → OpenAI) | In the template, Claude was a single point of failure for sentiment. |
| `MAX_RETRIES` / `REQUEST_TIMEOUT` passed to both SDKs | They were defined in config but never used. |
| Tests: fixed `test_ask_openai`, added config, error, fallback, budget and async tests | The core path asks for tests on configuration and provider errors; the template had none. |
| `main.py`: category validation, "no articles" message, no bare `except:` | Clearer failures for the user. |

## Known limitations

- **Sentiment is not fully consistent between runs.** Same label, but confidence moved by up to 10 points and the format varied. See [`evidence/07_sentiment_consistency.md`](./evidence/07_sentiment_consistency.md).
- **Async uses threads around synchronous SDK calls.** The rate limiters and the cost tracker aren't thread-safe. That's fine at 3 concurrent articles, but a larger scale would need a lock or the SDKs' native async clients.
- **The budget lives in memory.** It resets on every run and isn't shared between processes. Production would store it in a database.
- **NewsAPI's free plan** returns articles with a 24-hour delay and is limited to 100 requests/day.

## Ideas for improvement

`temperature=0` and JSON output for sentiment, SQLite storage for processed articles, response caching for repeated articles, a FastAPI endpoint, and a third provider (for example Gemini) for the fallback chain.
