# Multi-Provider News Summarizer

**Ironhack Lab — Two Brains, Zero Single Point of Failure**

## 1. Project Overview

A Python-based news analytics application that retrieves
news articles, generates concise summaries and performs
sentiment analysis using two independent LLM providers.

The application combines:

- NewsAPI for external news retrieval.
- OpenAI GPT-4o-mini for summarization.
- Cohere Command A for sentiment analysis.
- Bidirectional provider fallback.
- Automatic retries with exponential backoff.
- Provider-specific rate limiting.
- Token usage and estimated cost tracking.
- Budget protection.
- Synchronous and asynchronous processing.
- Automated unit testing.

Cohere intentionally replaces Anthropic, as permitted by the
original Ironhack instructions under Scenario - Note on LLM Providers.
The instructions explicitly permit alternative LLM providers and
recommend Cohere as an alternative for testing.

## 2. Application Architecture

```mermaid
flowchart TD
    A[User Input] --> B[Configuration Validation]
    B --> C[NewsAPI]
    C --> D[Article Extraction]
    D --> E[OpenAI Summarization]
    E --> F[Cohere Sentiment Analysis]
    F --> G[News Summary Report]
    G --> H[Cost and Performance Metrics]

    E -. On failure .-> I[Cohere Fallback]
    I --> F

    F -. On failure .-> J[OpenAI Fallback]
    J --> G
```

The output of the summarization model becomes the
input of the sentiment analysis model, demonstrating
LLM chaining.

## 3. Repository Structure

| File / Folder | Purpose |
|---|---|
| `README.md` | Project documentation |
| `instructions.md` | Original Ironhack instructions |
| `rubric.md` | Assessment criteria |
| `lab_proof.md` | Execution evidence and reflection |
| `screenshots/` | Visual execution and testing evidence |
| `news-summarizer/config.py` | Central configuration |
| `news-summarizer/news_api.py` | NewsAPI integration |
| `news-summarizer/llm_providers.py` | LLM integration, retries, fallback, rate limiting and costs |
| `news-summarizer/summarizer.py` | Synchronous and asynchronous processing |
| `news-summarizer/test_summarizer.py` | Automated unit tests |
| `news-summarizer/main.py` | Interactive application |
| `news-summarizer/requirements.txt` | Python dependencies |
| `news-summarizer/.env.example` | Safe configuration template |
| `news-summarizer/.gitignore` | Credential and temporary file protection |

The private `.env` file is created locally and must
never be committed.

## 4. Setup Instructions

### Prerequisites

- Python 3.10 or higher
- OpenAI API key
- Cohere API key
- NewsAPI key
- Git

Development environment used:

- macOS
- Python 3.11.18
- Conda environment: bootcamp-env

### Clone the repository

```bash
git clone https://github.com/sddas84/lab-api-integration.git
cd lab-api-integration
```

### Install dependencies

```bash
python -m pip install -r news-summarizer/requirements.txt
```

### Configure API credentials

```bash
cp news-summarizer/.env.example news-summarizer/.env
```

Replace the placeholder values in `.env` with valid
API credentials.

API keys can be obtained from:

- OpenAI: https://platform.openai.com/api-keys
- Cohere: https://dashboard.cohere.com/api-keys
- NewsAPI: https://newsapi.org/register

Never expose API credentials in code, screenshots,
Git commits or documentation.

## 5. Configuration

| Parameter | Value |
|---|---|
| OpenAI model | gpt-4o-mini |
| Cohere model | command-a-03-2025 |
| Maximum attempts | 3 |
| Request timeout | 30 seconds |
| Estimated budget threshold | USD 5.00 |
| OpenAI application rate limit | 500 RPM |
| Cohere application rate limit | 20 RPM |
| NewsAPI application rate limit | 10 RPM |
| Maximum concurrent articles | 3 |
| Maximum output tokens per LLM request | 200 |

Application rate limits do not override the provider's
actual account-level quotas.

The budget threshold applies to accumulated estimated
costs within the current execution.

## 6. Running the Application

Execute from the repository root:

```bash
python news-summarizer/main.py
```

The application requests:

1. News category
2. Number of articles (1-10)
3. Asynchronous or synchronous processing

Supported categories:

- Technology
- Business
- Health
- General
- Science
- Sports
- Entertainment

### Individual module checkpoints

```bash
python news-summarizer/config.py
python news-summarizer/news_api.py
python news-summarizer/llm_providers.py
python news-summarizer/summarizer.py
```

### Asynchronous processing

```bash
python news-summarizer/summarizer.py --async
```

## 7. Example Execution

Actual main application execution:

Date: 10 December 2026

Input:

- Category: business
- Number of articles: 3
- Async processing: yes

Example output:

```text
FINAL EXECUTION SUMMARY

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

Each processed article contains its source, publication
date, URL, summary, sentiment, model-estimated confidence,
emotional tone and provider information.

## 8. Testing

Run the automated test suite:

```bash
python -m pytest news-summarizer/test_summarizer.py -v
```

Actual result:

```text
44 passed in 0.73s
```

| Test Category | Passed |
|---|---:|
| Configuration | 3/3 |
| Cost tracking and budget | 5/5 |
| Token counting | 3/3 |
| NewsAPI integration | 4/4 |
| LLM providers and resilience | 10/10 |
| Rate limiting | 3/3 |
| News summarizer | 4/4 |
| Asynchronous processing | 4/4 |
| Retry exception regression tests | 8/8 |
| **Total** | **44/44** |

External API operations are mocked during unit testing.

Six additional resilience checks also passed,
demonstrating bidirectional fallback, retry recovery,
controlled failure, budget protection and token counting.

## 9. Execution Results

| Metric | Sync Test | Async Test | Main App |
|---|---:|---:|---:|
| Category | Technology | Technology | Business |
| Articles | 2 | 5 | 3 |
| Successful | 2 | 5 | 3 |
| Failed | 0 | 0 | 0 |
| LLM requests | 4 | 10 | 6 |
| Total tokens | 780 | 1,951 | 1,075 |
| Estimated cost | $0.002024 | $0.004798 | $0.002906 |
| Processing time | Not recorded | 15.69s | 11.32s |

Combined results:

- 10 successful article-processing instances
- 20 successful LLM requests
- 3,806 tokens
- $0.009728 estimated production cost

These totals exclude standalone provider connectivity
tests and include repeated articles across runs.

## 10. Cost Analysis

Standard pricing assumptions used in the application
(USD per million tokens):

| Provider | Input | Output |
|---|---:|---:|
| OpenAI GPT-4o-mini | $0.15 | $0.60 |
| Cohere Command A | $2.50 | $10.00 |

Cost calculation:

Estimated cost =
(input tokens × input price / 1,000,000)
+
(output tokens × output price / 1,000,000)

Actual API-reported usage is used for cost calculation,
including Cohere's reported billable units.

Across the three article-processing runs:

| Provider | Requests | Estimated Cost |
|---|---:|---:|
| OpenAI | 10 | $0.000528 |
| Cohere | 10 | $0.009200 |
| Total | 20 | $0.009728 |

Cohere trial usage is represented using equivalent
production pricing for comparison purposes.

These estimates are not actual invoices. Pricing
and provider quotas may change.

The two providers perform different tasks, so the cost
comparison is not a controlled model benchmark.

## 11. Reliability and Error Handling

The application implements:

- Independent provider rate limiters.
- Thread-safe token and cost tracking.
- Retries for temporary API failures.
- Exponential backoff.
- Automatic bidirectional provider fallback.
- Budget checks before API requests.
- Controlled error handling when both providers fail.
- Preservation of failed article records.
- Semaphore-based concurrency control.
- User input validation.

## 12. Known Limitations and Future Improvements

- NewsAPI generally supplies excerpts rather than
  complete article content.
- Generated summaries have not been independently
  fact-checked against the exact original excerpts.
- Sentiment confidence is model-estimated rather than
  statistically calibrated.
- Budget tracking is in-memory and does not persist
  across daily sessions.
- Concurrent requests may exceed the remaining
  estimated budget without advance cost reservations.
- Provider RPM settings do not enforce daily or
  monthly account quotas.
- NewsAPI failures and empty article results are not
  fully differentiated.
- Async performance improvement has not been measured
  using an identical synchronous comparison workload.
- Production-scale reliability has not been validated.

Potential improvements include response caching,
persistent cost tracking, structured sentiment output,
URL normalization, factual grounding checks and
controlled performance benchmarking.

## 13. Submission Evidence

See [lab_proof.md](./lab_proof.md) for execution evidence,
verification results and the learning reflection.

Supporting screenshots are located in `screenshots/`.

## 14. Original Lab References

- [Ironhack Instructions](./instructions.md)
- [Assessment Rubric](./rubric.md)

The original lab requires a pull request from the fork
to the upstream Ironhack repository. Reviewer feedback
should be addressed through updates to the same PR.

## 15. Post-Review Improvements

Following the first AI reviewer assessment:

- Corrected the pricing comment indentation in `config.py`.
- Replaced broad exception handling in the retry mechanism
  with explicit SDK and network exception types.
- Added HTTPX as a direct dependency.
- Added eight regression tests covering programming errors,
  authentication failures, rate limits, exponential backoff,
  retry exhaustion, fallback and budget exhaustion.
- All 44 automated tests passed in 0.73 seconds.

The original submission passed 36 tests in 0.71 seconds.
The additional tests strengthen the verification of
exception classification and provider resilience.

Evidence: [Post-review regression tests](screenshots/14_regression_tests_after_review.png).

### Repository Security

- [Root .gitignore](.gitignore)
- [Project .gitignore](news-summarizer/.gitignore)
- [Safe environment template](news-summarizer/.env.example)

The private `.env` file is intentionally excluded from
GitHub. The learning reflection is located in
[lab_proof.md](lab_proof.md), as required by the original
submission instructions.
