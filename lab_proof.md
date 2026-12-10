# Lab Proof — Multi-Provider News Summarizer

**Lab:** Two Brains, Zero Single Point of Failure  
**Author:** Soma Deb Das  
**Date:** 10 December 2026  
**Repository:** https://github.com/sddas84/lab-api-integration

## 1. Lab Objective

Build a reliable multi-provider news summarizer that
retrieves external news articles, chains LLM outputs,
handles provider failures, controls API request frequency,
tracks costs and supports concurrent processing.

OpenAI and Cohere were used as the two LLM providers,
with Cohere replacing Anthropic as permitted by the
original lab instructions.

## 2. Implementation Artifacts

| Artifact | Responsibility |
|---|---|
| [config.py](news-summarizer/config.py) | Environment and configuration validation |
| [news_api.py](news-summarizer/news_api.py) | External news retrieval |
| [llm_providers.py](news-summarizer/llm_providers.py) | Provider integration, costs, retries and fallback |
| [summarizer.py](news-summarizer/summarizer.py) | LLM chaining and concurrent processing |
| [test_summarizer.py](news-summarizer/test_summarizer.py) | Automated testing |
| [main.py](news-summarizer/main.py) | Interactive application |
| [requirements.txt](news-summarizer/requirements.txt) | Dependencies |
| [.env.example](news-summarizer/.env.example) | Safe configuration template |
| [README.md](README.md) | Setup, execution and cost documentation |

## 3. Execution Input and Final Output

Command:

```bash
python news-summarizer/main.py
```

Input:

| Parameter | Value |
|---|---|
| News category | Business |
| Number of articles | 3 |
| Async processing | Yes |
| Maximum concurrency | 3 |
| Summary provider | OpenAI GPT-4o-mini |
| Sentiment provider | Cohere Command A |

Actual final output:

```text
Processing mode: Asynchronous
Articles retrieved: 3
Successful articles: 3
Failed articles: 0
Success rate: 100.0%
Processing time: 11.32 seconds
Total estimated cost: $0.002906
Estimated cost per successful article: $0.000969

Processing completed successfully.
```

Evidence:
[Main application execution](screenshots/13_main_application.png)

## 4. Consolidated Execution Results

| Metric | Sync | Async | Main App |
|---|---:|---:|---:|
| Articles processed | 2 | 5 | 3 |
| Successful | 2 | 5 | 3 |
| Failed | 0 | 0 | 0 |
| LLM requests | 4 | 10 | 6 |
| Input tokens | 543 | 1,391 | 741 |
| Output tokens | 237 | 560 | 334 |
| Estimated cost | $0.002024 | $0.004798 | $0.002906 |
| Processing time | Not measured | 15.69s | 11.32s |

Combined results:

- 10/10 successful article-processing instances.
- 20 successful LLM requests.
- 3,806 total tokens.
- $0.009728 estimated production cost.

The combined results include repeated articles across
runs and exclude standalone provider connectivity tests.

Evidence:

- [Synchronous report](screenshots/09_news_summary_report.png)
- [Cost report](screenshots/10_news_summary_costs.png)
- [Asynchronous processing](screenshots/11_async_processing.png)

## 5. Automated Testing

Command:

```bash
python -m pytest news-summarizer/test_summarizer.py -v
```

Actual result:

```text
36 passed in 0.71s
```

| Test Category | Result |
|---|---:|
| Configuration | 3/3 |
| Cost tracking and budget | 5/5 |
| Token counting | 3/3 |
| NewsAPI integration | 4/4 |
| LLM providers and resilience | 10/10 |
| Rate limiting | 3/3 |
| News summarizer | 4/4 |
| Asynchronous processing | 4/4 |
| **Total** | **36/36** |

Evidence:
[Pytest results](screenshots/12_pytest_results.png)

## 6. Resilience and Rate Limiting

Six independent resilience checks passed:

| Scenario | Result |
|---|---|
| OpenAI to Cohere fallback | PASS |
| Cohere to OpenAI fallback | PASS |
| Both providers unavailable | PASS |
| Retry following temporary timeout | PASS |
| Budget exhaustion protection | PASS |
| Token counting | PASS |

Provider failures were simulated using mocking.
No actual LLM requests were made during these checks.

Rate-limiting results:

| Provider | Expected Delay | Observed Delay |
|---|---:|---:|
| OpenAI | 0.12s | 0.13s |
| Cohere | 3.00s | 3.00s |

Evidence:

- [Resilience tests](screenshots/08_resilience_tests.png)
- [Rate-limiting tests](screenshots/05_rate_limiting.png)

## 7. Security Verification

- All three API credentials present.
- All example placeholders verified as safe.
- Private `.env` excluded by Git.
- Private `.env` not tracked.
- API keys excluded from application output.

## 8. Failure Analysis

| Observed Issue | Root Cause | Resolution |
|---|---|---|
| NewsAPI script produced no output | Empty Python file | Verified line count and saved implementation |
| Missing API credentials | Keys stored in `.env.example` | Moved credentials to private `.env` |
| Incorrect placeholder validation | Validation expected different placeholder names | Used explicit expected values |
| BudgetExceededError import failure | Missing exception definition | Consolidated complete provider module |
| Incorrect placement of protection logic | Partial code edits | Replaced fragmented edits with complete module versions |

The Conda base environment also reported a missing
libarchive dependency. The bootcamp environment was
successfully activated and its Python interpreter
was verified before continuing.

## 9. Known Limitations

- Budget tracking is in-memory rather than persistent.
- Concurrent requests can exceed the remaining budget.
- Costs represent estimated production pricing,
  not actual invoices.
- Sentiment confidence is model-estimated.
- Summary accuracy has not been independently
  verified against the exact NewsAPI excerpts.
- NewsAPI errors and empty results are not fully
  differentiated.
- Async performance has not been benchmarked against
  an identical synchronous workload.

## 10. Learning Reflection

This lab helped me understand how independent APIs,
LLM chaining, fallback mechanisms, rate limiting,
cost tracking and asynchronous processing can be
combined into one application. I encountered issues
with environment configuration, empty files and
incorrect placement of code, which I resolved through
targeted diagnostics and complete module reviews.
Mocking enabled me to validate failure scenarios
without consuming API credits. My next improvements
would include persistent budget tracking, stronger
factual grounding and controlled performance
benchmarking. My reusable rule for future labs is
to verify the smallest likely failure point before
modifying code and to distinguish successful execution
from verified output quality.