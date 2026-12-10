# Lab proof: Multi-Provider News Summarizer

## Goal and artifacts

The goal was to build a news summarizer that uses OpenAI to summarize articles and Cohere to analyze sentiment, with Cohere as the fallback provider.

- [Provider configuration](./config.py)
- [LLM providers and cost tracking](./llm_providers.py)
- [Summarizer workflow](./summarizer.py)
- [Test suite](./test_summarizer.py)

## Runs and evidence

### Test suite

- **Command:** `conda run -n myproject python -m pytest -q`
- **Result:** 8 tests passed.
- **Evidence:** [Pytest output](./evidence/pytest.txt) and [test screenshot](./evidence/test-summarizer.png).

### Main application

- **Command:** `conda run --no-capture-output -n myproject python main.py`
- **Input:** Category `technology`, 3 articles, async processing disabled (`n`).
- **Evidence:** [Captured run](./evidence/main-run.txt).
- **Output:** The app fetched 3 articles and produced 2 summaries with sentiment results. It reported an estimated cost of $0.0023 across 4 LLM requests (775 tokens). [A separate console screenshot](./evidence/cost-summary.png) shows a generated summary and cost report from another run.

## Reflection

- **Challenge and solution:** Cohere's v2 response stores output in typed content parts, so the integration extracts text parts and tracks Cohere usage in the cost report.
- **Limitation:** One article in the main run failed with `'NoneType' object is not subscriptable` because an external article field was missing.
- **What I learned:** External providers can return different response shapes, and article data can omit fields the application expects.
- **Reusable rule for the next lab:** Validate external API fields before indexing or slicing them.
