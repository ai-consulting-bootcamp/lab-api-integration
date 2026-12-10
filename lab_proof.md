# Lab proof — Multi-Provider News Summarizer

## Goal and artifact

The goal was to build a news summarizer that retrieves articles, sends text to LLM providers, tracks costs, handles provider failures, and includes automated tests. The main artifact is the `news-summarizer/` application; this file is the reviewer entry point.

## Run, evidence, and final output

- Test command: `pytest test_summarizer.py -v` from `news-summarizer/`.
  - Evidence: [pytest results screenshot](./Screenshot%202026-12-10%20164756.png)
  - Output shown: 8 tests collected, with each test listed as `PASSED`.
- Main command: `python main.py` from `news-summarizer/`.
  - Input: category `general`, `1` article, async processing `n`.
  - Evidence: [main application screenshot](./Screenshot%202026-12-10%20164830.png)
  - Output shown: configuration validated, News API requested 1 article, 0 articles were fetched, and processing completed.

## Required reflection

1. **Multi-provider integration:** The summarizer separates news retrieval, LLM calls, and orchestration, so provider-specific code stays in `llm_providers.py` while `summarizer.py` passes article text between steps.
2. **Fallback logic:** The code has a fallback path when the primary summarization provider fails. The captured run did not trigger a provider failure, so fallback behavior still needs a dedicated failure test or run for stronger evidence.
3. **Cost tracking:** `CostTracker` records requests, token counts, and estimated cost. The unit tests verify that costs and budget checks work; a live article-processing cost was not produced because the run fetched no articles.
4. **Rate limiting:** The provider and News API classes track the time between requests. No rate-limit error appeared in the captured run.
5. **Code quality:** Mock-based tests made it possible to test API boundaries without making real provider calls. A reusable rule for the next lab is to test each external boundary with mocks before depending on a live API response.

## Failure or limitation

The first command shown in the main-app screenshot reports an `ImportError` for `AsyncNewsSummarizer`; the subsequent synchronous run completed after the import was adjusted. The successful run requested only one article and received none, so it does not demonstrate processing 3–5 articles or a generated news report. The next check should be to verify the News API response/key and run the application with 3–5 available articles.

## Short reflection

The main challenge was connecting external APIs while keeping tests deterministic and secrets in environment variables. I addressed this by separating provider modules, mocking API calls in `test_summarizer.py`, and adding cost and rate-limit tracking. I learned that a passing mocked test suite does not prove that a live API run will return usable data; I would improve the project by adding an explicit empty-response test and a reproducible fixture for the 3–5 article demonstration.
