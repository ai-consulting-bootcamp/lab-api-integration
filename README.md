# Two brains, zero single point of failure

A Python news summarizer for the Ironhack Day 9 API Integration lab. It fetches top headlines from NewsAPI, summarizes the available article information with OpenAI, and uses Cohere for sentiment analysis and summary fallback.

The application retains a synchronous default and adds an optional bounded asynchronous mode for processing several articles concurrently.

## Architecture

Both modes fetch the same NewsAPI fields and use one shared `LLMProviders` instance and `CostTracker` per run. OpenAI is the primary summarizer. Cohere replaces Anthropic as the summary fallback and sentiment provider. Each article is summarized before its sentiment is analyzed.

The asynchronous mode follows the course's thread-based `asyncio.to_thread` pattern. Synchronous SDK calls and rate-limit waits run in worker threads, while an `asyncio.Semaphore` bounds concurrent articles (three by default). Results and failures are reported in input order. Provider-specific locks protect request scheduling; the cost tracker uses a shared lock and reserves an estimated maximum request cost before admitting concurrent calls. Requests already in progress may still complete after the local safeguard blocks new work. This is a local estimate, not an externally enforced spending cap.

## Files

| File or folder | Purpose |
|---|---|
| `config.py` | Runtime environment loading and validation. |
| `news_api.py` | NewsAPI headline retrieval and normalization. |
| `llm_providers.py` | OpenAI and Cohere calls, bounded retries, rate limits, fallback, thread-safe usage and cost tracking. |
| `summarizer.py` | Sequential and bounded concurrent article workflows. |
| `main.py` | Interactive CLI for synchronous or asynchronous execution. |
| `test_summarizer.py` | Offline tests with dummy configuration and mocked clients. |
| `requirements.txt` | Runtime and test dependencies. |
| `.env.example` | Credential variable names with empty values and safe defaults. |
| `lab_proof.md` | Lab evidence, baseline results, test links, limitations, and reflection. |
| `lab_summary.md` | Short project summary. |
| `evidence/` | Original baseline, sync/async execution screenshots, and sanitized test evidence. |
| `instructions.md`, `rubric.md` | Original course instructions and rubric. |
| `COHERE-CHANGES.md` | Authoritative Cohere substitution notes. |

## Setup and configuration

Activate the existing Conda environment and install the project requirements:

```bash
conda activate Day_1
python -m pip install -r requirements.txt
```

Create a private `.env` from the template in Git Bash, then enter credentials locally:

```bash
cp .env.example .env
```

At runtime, the application reads `OPENAI_API_KEY`, `COHERE_API_KEY`, and `NEWS_API_KEY`. The template also sets `ENVIRONMENT`, `MAX_RETRIES`, `REQUEST_TIMEOUT`, and `DAILY_BUDGET`. `.gitignore` excludes `.env` while allowing `.env.example` to be tracked. Never put real credentials in source files or the template.

## Run the application

```bash
python main.py
```

Enter a category (`technology`, `business`, `health`, or `general`), an article count from 1 to 10, then answer `y` or `n` to the async prompt. Press Enter to retain the synchronous default. The prompt also accepts `sync` or `async`. The report identifies the mode, article results and providers, token usage, estimated costs, failures, and elapsed processing time.

For a three-article comparison in Git Bash, run the program once in each mode with the same settings:

```bash
printf 'technology\n3\nn\n' | python main.py
printf 'technology\n3\ny\n' | python main.py
```

Each invocation retrieves current NewsAPI results independently, so it may not process the same article set. The owner-reported live comparisons below use the same reported titles and URLs, though full article fields were not compared.

## Original synchronous baseline (preserved)

The project owner manually ran the synchronous application with category `technology` and count `3`. The run exited with code `0`; three articles were retrieved and processed with no failures.

| Article | Source | Summary provider | Sentiment | Confidence | Tone | Estimated cost |
|---|---|---|---|---:|---|---:|
| EXCLUSIVE: Injustice 3 Story Synopsis Reveals First Game Details | Insider Gaming | OpenAI | positive | 85% | excited | $0.00065960 |
| Update to the Warhammer 40,000 rules site | Warhammer Community | OpenAI | neutral | 85% | informative | $0.00067375 |
| The best games of 2026, picked by NPR's staff | NPR | OpenAI | positive | 85% | enthusiastic | $0.00069510 |

The six LLM requests reported 2,672 input tokens and 227 output tokens. Estimated production cost was **$0.00202845**: OpenAI **$0.00016845** and Cohere **$0.00186000**. These are provider-usage-based production price estimates, not trial-account charges. Confidence values are model-reported and are not calibrated probabilities.

This is the original live screenshot evidence at [evidence/live_execution.png](evidence/live_execution.png). The later paired runs below are a separate comparison.

## Live performance evidence

There were two separate authenticated live comparisons. The first is documented from the original owner-supplied terminal output; the second is visible in the execution screenshots. Each used `technology`, three articles, and six LLM requests per mode. Both comparisons reported the same titles and URLs in the same order.

| Evidence set | Mode | Input / output tokens | Total tokens | Estimated production cost | Duration |
|---|---|---:|---:|---:|---:|
| First comparison: supplied terminal output | Synchronous | 2,689 / 267 | 2,956 | $0.00215840 | 11.61 s |
| First comparison: supplied terminal output | Asynchronous | 2,681 / 258 | 2,939 | $0.00213300 | 8.52 s |
| Second comparison: [sync screenshot](evidence/sync_execution.png) | Synchronous | 2,684 / 262 | 2,946 | $0.00214290 | 9.16 s |
| Second comparison: [async screenshot](evidence/async_execution.png) | Asynchronous | 2,664 / 242 | 2,906 | $0.00208090 | 8.72 s |

Async was faster in both observed comparisons: 3.09 seconds (26.6%; about 1.36x speedup) in the first, and 0.44 seconds (about 4.8%; about 1.05x) in the second. Averaging the two durations per mode gives 10.385 seconds synchronous and 8.620 seconds asynchronous, an approximately 17.0% reduction. This is a descriptive average of two comparisons, not a general benchmark; the size of the observed benefit varied. Estimated costs differed by $0.00002540 in the first comparison and $0.00006200 in the second, so the results do not show that concurrency inherently lowers token use or operational cost. The application's estimated input and output token fields were zero in both comparisons; the nonzero token totals shown above were provider-reported. Costs are production-price estimates.

The three reported articles were "I Went To A 'Parents Should Know Before You Buy GTA 6' Talk This Weekend" (Kotaku), "Critical ASP.NET NemesIIS Flaw Draws Exploitation Attempts Just Hours After Disclosure" (The Hacker News), and "EXCLUSIVE: Injustice 3 Story Synopsis Reveals First Game Details" (Insider Gaming). Their full retrieved fields were not compared independently, despite matching reported titles and URLs.

In the first comparison, the second article was neutral/informative synchronously and negative/concerned asynchronously, both at 85% model-reported confidence; the other two were neutral in both modes. In the second comparison, the second article was neutral/informative in both modes, also at 85%; the first was neutral and the third positive in both modes. Summaries and sentiment vary across executions. These observations do not establish that asynchronous processing caused the sentiment difference. Confidence is not calibrated. The [original synchronous baseline screenshot](evidence/live_execution.png) remains preserved separately.

## Automated tests

Tests run in `Day_1` with dotenv loading disabled, explicit dummy settings, and mocked NewsAPI and LLM clients. The complete suite now includes the 28 baseline tests plus asynchronous coverage for worker-thread retrieval, overlap, concurrency limits, shared rate limits and cost tracking, fallback, partial article failure, budget interruption, empty results, ordering, and CLI mode selection.

The final expanded suite passed **38 tests**; its result is recorded in [sanitized pytest output](evidence/pytest_output.txt). The [current pytest screenshot](evidence/pytest_results.png) also shows all 38 passing tests. The original synchronous baseline screenshot is preserved at [evidence/live_execution.png](evidence/live_execution.png).

## Cost and reliability notes

- OpenAI uses `gpt-4o-mini`; Cohere uses `command-a-03-2025` and `ClientV2`.
- SDK retries are disabled; the integration applies bounded retries using `MAX_RETRIES` and sanitizes provider errors.
- Provider-reported token use is preferred. Local token counts are labelled estimates; Cohere billed units are used for cost when available.
- Rate-limit state and cost tracking are shared safely across worker threads. The concurrent budget safeguard reserves estimated request cost before dispatch, but token use can differ from estimates and already-running requests may complete.
- Budget and rate-limit state exist only for the current process. They do not persist across runs, and the budget is not a hard provider-side cap.
- NewsAPI may return only excerpts. Sentiment is generated from the summary, not the complete article, and model-reported confidence is not calibrated.
- The comparison uses two observations per mode. More repeated runs with captured, equivalent article content would be needed for a stronger performance conclusion.
- Concurrency can lower measured latency without necessarily lowering operational cost or improving output consistency.

## Project links

- [Lab proof and execution evidence](lab_proof.md)
- [Short lab summary](lab_summary.md)
- [Course instructions](instructions.md)
- [Grading rubric](rubric.md)
- [Cohere substitution notes](COHERE-CHANGES.md)
