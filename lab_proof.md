# LAB | Two Brains, Zero Single Point of Failure

**Author:** Ha Son Phuong  
**Date:** December 10, 2026  
**Path:** Core path plus Part 5 asynchronous processing with OpenAI and Cohere

## 1. Lab Goal

I built a NewsAPI workflow that summarizes available article information with OpenAI and uses Cohere for sentiment analysis and summary fallback. The application supports sequential processing and an optional bounded asynchronous mode, with shared rate-limit handling, token tracking, and estimated cost safeguards.

## 2. Code and Supporting Files

- [Runtime configuration](config.py)
- [NewsAPI client](news_api.py)
- [OpenAI and Cohere providers](llm_providers.py)
- [Synchronous and asynchronous summarization workflows](summarizer.py)
- [Command-line application](main.py)
- [Automated tests](test_summarizer.py)
- [Dependencies](requirements.txt)
- [Safe environment template](.env.example)
- [Project setup and results](README.md)
- [Short lab summary](lab_summary.md)
- [Original lab instructions](instructions.md)
- [Grading rubric](rubric.md)
- [Cohere substitution notes](COHERE-CHANGES.md)

## 3. Input and Execution

I ran both modes with category `technology` and article count `3`:

```bash
printf 'technology\n3\nn\n' | python main.py
printf 'technology\n3\ny\n' | python main.py
```

The commands match both authenticated comparison pairs. The first pair's results were supplied as terminal output; the second pair is shown in the linked screenshots. All four runs used the same category and article count and returned normally; explicit exit codes were not recorded. Async mode uses `asyncio.to_thread` for the existing synchronous clients and processes up to three articles concurrently. Both pairs reported the same titles and URLs in the same order, but full article content was not compared field by field.

## 4. Execution Evidence

The original baseline, both sync/async comparison screenshots, and pytest screenshots are stored inside this repository at the linked paths. The first comparison is recorded from the original terminal output; the second is evidenced by the two execution screenshots.

| Check | Input | Result |
|---|---|---|
| NewsAPI | US, technology, 3 requested | 3 articles retrieved; titles, sources, dates, URLs, and descriptions returned. |
| OpenAI direct summary | Short public-park sample | Passed; 28 input and 14 output tokens, both provider-reported; estimated cost $0.0000126. |
| Cohere sentiment | Short public-park sample | Passed; positive, 95% model-reported confidence, optimistic and community-focused tone; 661 input and 36 output tokens; estimated cost $0.000585. |
| Cohere direct summary | Short bakery sample | Passed; 512 input and 16 output tokens; estimated cost $0.0001725. |
| Original synchronous baseline screenshot | Earlier `technology`, `3` run | [Repository evidence: `evidence/live_execution.png`](evidence/live_execution.png). It preserves the earlier three-article output and its original totals. |
| Supplied run summary, synchronous | `technology`, `3` | 3 retrieved, 3 processed, 0 failed; 6 requests; 2,689 input and 267 output tokens; $0.00215840; 11.61 seconds. |
| Supplied run summary, asynchronous | `technology`, `3` | 3 retrieved, 3 processed, 0 failed; 6 requests; 2,681 input and 258 output tokens; $0.00213300; 8.52 seconds. |
| Screenshot-captured synchronous execution | `technology`, `3` | [Repository evidence: `evidence/sync_execution.png`](evidence/sync_execution.png); 3 retrieved, 3 processed, 0 failed; 6 requests; 2,684 input and 262 output tokens; $0.00214290; 9.16 seconds. |
| Screenshot-captured asynchronous execution | `technology`, `3` | [Repository evidence: `evidence/async_execution.png`](evidence/async_execution.png); 3 retrieved, 3 processed, 0 failed; 6 requests; 2,664 input and 242 output tokens; $0.00208090; 8.72 seconds. |
| Expanded pytest screenshot | Day_1 test suite | [Repository evidence: `evidence/pytest_results.png`](evidence/pytest_results.png); 38 passed. |
| Expanded offline suite output | Day_1; dotenv disabled; mocked clients | [Sanitized output: `evidence/pytest_output.txt`](evidence/pytest_output.txt); 38 passed, including async tests. |

The separate provider outputs included the OpenAI summary, "The city inaugurated a public park featuring walking paths and a community garden," and the Cohere summary, "The neighborhood bakery extended its hours in response to increased local demand." The sentiment test returned positive with 95% model-reported confidence.

The original baseline screenshot reports 2,672 input tokens, 227 output tokens, and $0.00202845 estimated production cost. The application's estimated input and output token fields were zero in both new pairs; the nonzero token totals listed above were provider-reported. The supplied text pair totals 2,956 tokens/$0.00215840 synchronous and 2,939/$0.00213300 asynchronous. The screenshot pair totals 2,946/$0.00214290 synchronous and 2,906/$0.00208090 asynchronous. These amounts are production-price estimates, not actual account charges.

Async was faster in both comparisons: 3.09 seconds (26.6%, about 1.36x) in the first and 0.44 seconds (about 4.8%, about 1.05x) in the second. Averaging both observations per mode gives 10.385 seconds synchronous and 8.620 seconds asynchronous, an approximately 17.0% reduction. This is a descriptive average of two observations, not a general benchmark; the measured benefit varied. The estimated costs differed by $0.00002540 in the first pair and $0.00006200 in the second. Neither comparison shows that async generally lowers operational cost or token use.

The expanded automated suite preserves the 28 baseline tests and adds tests for worker-thread news retrieval, concurrent overlap, bounded concurrency, shared provider rate limits and cost totals, async fallback, partial article failures, budget interruption, empty results, stable ordering, and CLI mode selection. Fallback and failure behavior are tested with mocks, not a real provider outage.

## 5. Final Output

| Article | Source | Screenshot pair: sync / async | Supplied text pair: sync / async |
|---|---|---|---|
| I Went To A 'Parents Should Know Before You Buy GTA 6' Talk This Weekend | Kotaku | Neutral / neutral | Neutral / neutral |
| Critical ASP.NET NemesIIS Flaw Draws Exploitation Attempts Just Hours After Disclosure | The Hacker News | Neutral, 85%, informative / neutral, 85%, informative | Neutral, 85%, informative / negative, 85%, concerned |
| EXCLUSIVE: Injustice 3 Story Synopsis Reveals First Game Details | Insider Gaming | Positive, 85%, excited / positive, 85%, excited | Neutral / neutral |

Both pairs report the same three titles and URLs in the same order, and both modes used OpenAI for summaries and Cohere for sentiment. Summaries and sentiment varied between these separate executions; model output variability may explain the first pair's sentiment difference. The evidence does not show that asynchronous execution caused it. Confidence is model-reported, not calibrated. The earlier three-article baseline remains documented in the [README](README.md) and [baseline screenshot](evidence/live_execution.png).

## 6. Failure and Limitations

Both latest live runs processed all three reported articles with zero failures. NewsAPI may provide excerpts rather than full article text, so summaries can omit context. Sentiment is assessed from the generated summary, and confidence is model-reported rather than calibrated.

The async path runs synchronous SDK calls in worker threads. Per-provider rate limits and shared cost records are protected across those threads. The local budget safeguard reserves estimated cost before admitting calls, but provider token use can differ from the estimate. It is not an externally enforced spending cap, and already-running requests may complete after new work is blocked. The state is in memory for one process.

These are two small-sample live comparisons. The full article fields were not compared, and NewsAPI results may vary between runs. Network latency and model variability may influence timings and output. Concurrency can reduce measured latency without necessarily lowering operational cost or improving output consistency. NewsAPI and Cohere remain required for retrieval and sentiment, respectively.

The current screenshots expose the local account name `psonh`, hostname `Prometheus`, and, in the pytest image, a Windows user path. These are not credentials, but they are unnecessary personal details and should be redacted before a public resubmission. No credentials or authentication headers were visible.

## 7. Learning Reflection and Reusable Rule

The main challenge in this lab was connecting several API providers while keeping the application reliable, testable and secure. I addressed this by implementing and testing each integration individually before combining them into the complete application. I also learned that API providers report token consumption differently and that estimated production costs do not necessarily reflect actual account charges. Using ChatGPT for planning and review, Codex for implementation, and manual authenticated tests helped me distinguish working code from verified functionality.

Reusable rule: Test every external integration independently before connecting it to a larger workflow, protect credentials from unnecessary exposure, and verify both successful execution and failure handling.

## Completion Status

The synchronous baseline and two authenticated execution comparisons are documented with their respective evidence sources. The Part 5 asynchronous implementation and 38-test offline suite are complete. See the [README](README.md) and [short summary](lab_summary.md).
