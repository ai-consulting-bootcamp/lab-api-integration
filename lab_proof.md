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

## 11. Post-Review Revision and Verification

### Required Fixes Addressed

| Reviewer Finding | Resolution |
|---|---|
| Pricing comment indentation | Corrected in config.py |
| Broad retry exception handling | Replaced with explicit SDK and network exceptions |
| Missing .gitignore evidence | Both committed ignore files linked below |
| Private .env not submitted | Intentionally excluded to protect credentials |
| Cohere instead of Anthropic | Explicitly permitted by the original lab instructions |
| Missing lab_summary.md | Reflection retained in lab_proof.md as instructed |

### Optional Improvements Implemented

- Explicit HTTPX dependency.
- Eight additional regression tests.
- Daily operational failure-monitoring statement.
- Direct links to both .gitignore files.

### Regression Test Results

| Test Suite | Passed | Failed | Duration |
|---|---:|---:|---:|
| Original submission | 36 | 0 | 0.71s |
| After retry implementation revision | 36 | 0 | 0.70s |
| Expanded regression suite | 44 | 0 | 0.73s |

Evidence:
[44 passing regression tests](screenshots/14_regression_tests_after_review.png)

The eight additional tests verify:

- Programming errors propagate without retry or fallback.
- OpenAI and Cohere authentication errors activate fallback
  without unnecessary retries.
- HTTP 429 errors can recover through retries.
- HTTP 503 errors trigger exponential backoff.
- Exhausted SDK retries activate fallback.
- Budget exhaustion prevents retries and fallback.

### Regression Test Debugging

Four new OpenAI regression tests initially failed because
generic mocked HTTP objects did not satisfy the installed
SDK's exception-construction requirements. The fixtures
were corrected to use native HTTP request and response
objects without making network calls. All 44 tests
subsequently passed.

The lesson is to distinguish test-fixture failures from
application failures and use SDK-compatible objects when
testing exception construction.

### Security Verification

Committed security artifacts:

- [Root .gitignore](.gitignore)
- [Project .gitignore](news-summarizer/.gitignore)
- [Safe .env.example](news-summarizer/.env.example)
- [Configuration validation evidence](screenshots/01_configuration_validation.png)

Previously verified results:

- All required API credentials present locally.
- All example placeholders safe.
- Private .env ignored by Git.
- Private .env not tracked.
- Python and pytest cache files ignored.
- No exact API key values found in the pre-commit scan.

The private .env is intentionally not submitted.

### Provider Selection Clarification

The original lab instructions explicitly permit alternative
LLM providers under Scenario - Note on LLM Providers and
recommend Cohere as an alternative for testing.

OpenAI and Cohere therefore remain the selected providers.
The environment variables, dependencies, configuration,
implementation and tests consistently reflect this choice.

The learning reflection remains in Section 10 of this file,
in accordance with the original submission instructions.

### Daily Operational Monitoring

The first failure mode I would monitor in a daily workflow
is API quota exhaustion or rate-limit rejection (HTTP 429),
particularly for the Cohere trial account. I would track
retry frequency, fallback activation, failed article counts
and accumulated token costs, with alerts when configured
thresholds are exceeded.

### Post-Review Live Execution

Following the retry exception-handling revision and
successful completion of all 44 automated tests,
the application was tested against the live APIs.

Command: `python news-summarizer/main.py`

Input: science news, 3 articles, asynchronous processing.

| Metric | Actual Result |
|---|---:|
| Articles retrieved | 3 |
| Successful articles | 3 |
| Failed articles | 0 |
| Success rate | 100% |
| Processing time | 9.52 seconds |
| OpenAI requests | 3 |
| Cohere requests | 3 |
| Total requests | 6 |
| Input tokens | 846 |
| Output tokens | 369 |
| Total tokens | 1215 |
| OpenAI estimated cost | $0.000175 |
| Cohere estimated cost | $0.002890 |
| Total estimated cost | $0.003065 |
| Estimated cost per article | $0.001022 |

No provider fallback was required during this live run.
The revised fallback and retry behaviour was verified
separately through mocked regression tests.

Evidence:
[Post-review live execution](screenshots/15_live_execution_after_review.png)
