# Lab proof — Multi-Provider News Summarizer

## Goal and artifact

The goal was to build a news summarizer that retrieves articles, sends text to LLM providers, tracks costs, handles provider failures, and includes automated tests. The main artifact is the `news-summarizer/` application; this file is the reviewer entry point.

## Run, evidence, and final output

### Updated run

- Test command: `pytest test_summarizer.py -v` from `news-summarizer/`.
  - Evidence: [updated run screenshot 1](./Screenshot%202026-12-10%20173544.png)
  - Output shown: `8 passed, 9 warnings in 2.00s`.
- Main command: `python main.py` from `news-summarizer/`.
  - Input: category `technology`, `5` articles, async processing `n`.
  - Evidence: [updated run screenshot 1](./Screenshot%202026-12-10%20173544.png), [updated report screenshot 2](./Screenshot%202026-12-10%20173613.png), and [updated cost summary screenshot 3](./Screenshot%202026-12-10%20173634.png).
  - Output shown: configuration was validated, 5 articles were fetched, and 4 articles produced summaries and sentiment results. One article failed with `'NoneType' object is not subscriptable`, but processing continued.
  - Cost summary: 8 provider requests, `$0.0042` total cost, 1,491 total tokens (962 input and 529 output), and `$0.000523` average cost per request. The application finished with `Processing complete!`.

### Earlier run

- The earlier test evidence is available in the [original pytest screenshot](./Screenshot%202026-12-10%20164756.png).
- The earlier main-app run used category `general`, requested `1` article, and received `0` articles; it is available in the [original main application screenshot](./Screenshot%202026-12-10%20164830.png).

## Required reflection

1. **Multi-provider integration:** The updated run shows OpenAI generating summaries and Cohere analyzing sentiment for the successfully processed articles. Separating retrieval, provider calls, and orchestration keeps those responsibilities manageable.
2. **Fallback logic:** The code has a fallback path when the primary summarization provider fails. The screenshots do not show that fallback activating; the observed failure was an article-data error, which was caught so the remaining articles could continue.
3. **Cost tracking:** `CostTracker` recorded 8 requests, 1,491 tokens, and an estimated total cost of `$0.0042` in the updated live run. The tests also verify request totals and budget checks.
4. **Rate limiting:** The provider and News API classes track the time between requests. No rate-limit error appeared in either captured run.
5. **Code quality:** The updated test run passed all 8 tests, although pytest reported 9 warnings. The article-level exception handling allowed 4 valid articles to complete instead of stopping the whole batch.

## Failure or limitation

The earlier main-app screenshot reports an `ImportError` for `AsyncNewsSummarizer`, but the newer synchronous run completed successfully after the import was adjusted. The newer run met the 3-5 article requirement by fetching 5 technology articles, but one article still failed with `'NoneType' object is not subscriptable`, so only 4 reports were generated. The next improvement should validate article fields before processing and add a regression test for incomplete API data.

## Short reflection

The main challenge was connecting external APIs while keeping tests deterministic and secrets in environment variables. The updated run confirmed that the live pipeline can fetch and process a 5-article batch, track costs, and continue after one malformed article. I learned that both mocked tests and defensive validation are needed because a passing test suite does not guarantee complete live API data; I would add an explicit incomplete-article test and demonstrate the fallback path separately.
