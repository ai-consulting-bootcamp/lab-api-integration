# Two brains, zero single point of failure

A synchronous news summarizer for the Ironhack Day 9 API Integration lab. It retrieves headlines with NewsAPI, asks OpenAI to summarize the available article information, and uses Cohere for sentiment analysis and as the summary fallback.

## Architecture

`main.py` loads runtime configuration and collects the category and article count. `NewsSummarizer` retrieves articles through `NewsAPI`, sends a guarded summary prompt through `LLMProviders`, then analyzes the resulting summary with Cohere. One `LLMProviders` instance and its `CostTracker` are shared for the whole run.

OpenAI is the primary summarizer. Cohere replaces Anthropic from the original lab as the secondary provider and sentiment analyst. The fallback is used for appropriate transient provider failures; invalid credentials and permanently invalid requests are not retried. Cohere sentiment is requested as JSON and checked before it is included in the report.

## Files

| File | Purpose |
|---|---|
| `config.py` | Loads and validates runtime settings without loading credentials at import time. |
| `news_api.py` | Retrieves and normalizes NewsAPI top headlines. |
| `llm_providers.py` | OpenAI and Cohere calls, retries, rate limits, fallback, usage and cost estimates. |
| `summarizer.py` | Synchronous article orchestration and per-run result/failure aggregation. |
| `main.py` | Interactive command-line application. |
| `test_summarizer.py` | Offline tests using dummy values and mocked clients. |
| `requirements.txt` | Required Python packages. |
| `.env.example` | Environment-variable names and safe defaults, with blank credentials. |
| `lab_proof.md` | Execution evidence, outputs, limitations and reflection placeholder. |
| `instructions.md` | Original lab instructions. |
| `rubric.md` | Original grading rubric. |
| `COHERE-CHANGES.md` | Authoritative provider substitution instructions. |

## Setup

Activate the existing Conda environment and install the project dependencies:

```bash
conda activate Day_1
python -m pip install -r requirements.txt
```

Create a private local `.env` from the template, then enter credentials locally:

```bash
cp .env.example .env
```

The application reads `OPENAI_API_KEY`, `COHERE_API_KEY`, and `NEWS_API_KEY` at runtime. The template also documents `ENVIRONMENT`, `MAX_RETRIES`, `REQUEST_TIMEOUT`, and `DAILY_BUDGET`. `.gitignore` excludes `.env` and allows `.env.example` to be tracked. Never put actual credentials in the template or source files.

## Run the application

```bash
python main.py
```

Enter a category (`technology`, `business`, `health`, or `general`) and an article count from 1 to 10. For the verified first run, enter `technology` and `3`.

The report displays each article’s title, source, publication date, URL, summary provider, summary, sentiment, model-reported confidence, emotional tone, token usage and estimated production cost. It then reports retrieved, successful and failed article counts, run-wide token totals, and aggregate cost.

## Run automated tests

```bash
python -m pytest -q
```

The test module disables python-dotenv and passes explicit dummy configuration. Provider and NewsAPI clients are mocked, so the tests do not read `.env` or send requests.

## Reliability and cost tracking

- OpenAI uses `gpt-4o-mini`; Cohere uses `command-a-03-2025` and `ClientV2`.
- Provider calls use the configured timeout and per-provider rate limits. SDK retries are disabled so bounded retries use `MAX_RETRIES` without multiplying SDK retry behavior.
- Provider-reported token usage is preferred. When usage is absent, local tiktoken or character-based counts are marked as estimates. Cohere `billed_units` are used for its cost calculation when available.
- Costs use the course’s per-token production pricing assumptions. They are estimates, not actual trial-account charges. If a model has no pricing entry, the cost is shown as unavailable rather than zero.
- The budget safeguard and rate-limit state are held in memory for this run. They do not persist across runs or processes, and the budget setting is not an externally enforced spending cap.

## Verified example results

The project owner manually ran `python main.py` with category `technology` and count `3`. The application exited with code `0`.

| Article | Source | Summary provider | Sentiment | Confidence | Tone | Estimated cost |
|---|---|---|---|---:|---|---:|
| EXCLUSIVE: Injustice 3 Story Synopsis Reveals First Game Details | Insider Gaming | OpenAI | positive | 85% | excited | $0.00065960 |
| Update to the Warhammer 40,000 rules site | Warhammer Community | OpenAI | neutral | 85% | informative | $0.00067375 |
| The best games of 2026, picked by NPR's staff | NPR | OpenAI | positive | 85% | enthusiastic | $0.00069510 |

All three articles were retrieved and processed; none failed. The run made six LLM requests and used 2,672 input tokens and 227 output tokens, all provider-reported. The estimated production cost was **$0.00202845**: OpenAI **$0.00016845** and Cohere **$0.00186000**. Confidence values are model-reported assessments, not calibrated probabilities.

Separate owner-run live tests also succeeded: NewsAPI retrieved three US technology articles; OpenAI returned a one-sentence summary with 28 input and 14 output tokens; Cohere returned sentiment with 661 input and 36 output tokens; and a direct Cohere summary used 512 input and 16 output tokens. The individual provider test cost estimates were $0.0000126, $0.000585, and $0.0001725 respectively. The authenticated outputs are owner-reported; no live calls were made as part of this documentation update.

The automated suite passed **28 tests**. Mocked tests exercise transient fallback and both-provider failure. No real provider outage was induced.

## Known limitations

- NewsAPI can return partial article content or excerpts. Summaries should be checked against original sources when factual fidelity matters.
- Sentiment is applied to the generated summary, not the full article, and its confidence score is not statistically calibrated.
- Production-price estimates can differ from actual provider charges; Cohere usage tokens and billed units can differ.
- The budget tracker and rate limiter are in-memory and per run/client instance. The budget is not a hard spending cap.
- Fallback was verified with mocked failures, not a real outage. Cohere is still required for sentiment, and NewsAPI is still required for retrieval.
- Async processing and the other advanced challenges were excluded because the rubric marks them optional.

## Assignment and submission links

- [Original lab instructions](instructions.md)
- [Grading rubric](rubric.md)
- [Cohere substitution notes](COHERE-CHANGES.md)

The original submission workflow is to fork the lab repository, keep the repository scoped to this lab, and open a pull request after review. Never stage or submit actual credential files.
