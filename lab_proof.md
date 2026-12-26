# Lab proof

I built the summarizer as small testable Python modules, using dependency injection and mocks so provider failures, fallback behavior, cost tracking, rate limiting, and async concurrency can be verified without spending API credits; the main limitation is that a live run still depends on valid NewsAPI, OpenAI, and Anthropic credentials, and a future improvement would be persistent caching to avoid reprocessing the same article.

## Evidence

- Run `python -m pytest test_summarizer.py -v` to verify the mocked workflow.
- Run `python main.py` with live keys to capture the requested 3–5 article screenshot/output.
