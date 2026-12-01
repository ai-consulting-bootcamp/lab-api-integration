## Lab 6.1 Proof — API and Integration Patterns

## Reflection
Adapting the lab to use Google Gemini instead of Anthropic required aligning configuration variable names, SDK client calls, and unit test mocks across modules while isolating dependencies inside a virtual environment. Passing OpenAI article summaries into Gemini sentiment analysis—with automatic fallback to OpenAI and per-provider rate limiting and cost tracking—showed how multi-provider pipelines stay reliable and inexpensive ($0.0003 for 3 articles / 6 requests in our test run). In the future, I would add response caching, retry backoff on transient 503 errors, and thread locks around shared cost/rate-limit state during concurrent async runs.

## Sample Run & Evidence
- **Input:** Category `technology`, `3` articles, async processing `y` (`max_concurrent=3`).
- **Failure / Limitation Encountered:** Google Gemini returned `503 UNAVAILABLE` ("This model is currently experiencing high demand") during sentiment analysis on one article, which triggered the OpenAI fallback without failing the batch.
- **Evidence & Final Output:** See [test_summarizer.py](test_summarizer.py), [main.py](main.py), and the `NEWS SUMMARY REPORT` / `COST SUMMARY` output (`Total requests: 6`, `Total cost: $0.0003`, `Total tokens: 1,004`, `✓ Processing complete!`).