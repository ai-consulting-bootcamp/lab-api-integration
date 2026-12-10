# Lab proof: Two brains, zero single point of failure

Start here. Setup and file map: [`README.md`](./README.md).

## 1. Goal and changed artifacts
Goal: a news summarizer with two LLM providers and no single point of failure. OpenAI summarizes, Cohere analyses sentiment, and Cohere takes over if OpenAI fails. I changed `llm_providers.py`, `summarizer.py`, `config.py` and `test_summarizer.py` from Anthropic to Cohere (see [`COHERE-CHANGES.md`](./COHERE-CHANGES.md)), added `AsyncNewsSummarizer` and fixed a null-data bug in `news_api.py`.

## 2. Input and evidence
- Input: `python main.py` → category `health`, `4` articles, async `y`.
- Evidence: [`evidence/run_main.txt`](./evidence/run_main.txt): 4 of 4 articles, 8 requests, $0.0044.
- Fallback input: `OPENAI_API_KEY=sk-broken python summarizer.py`. Evidence: [`evidence/run_fallback.txt`](./evidence/run_fallback.txt). OpenAI returned 401, Cohere wrote both summaries and both sentiments, and the report was complete.
- Tests: `pytest test_summarizer.py -v` → 11 passed, including the regression test for the null bug.

**Screenshot: pytest, 11 passed**

![pytest: 11 passed](./evidence/screenshots/pytest_11_passed.png)

**Screenshot: main app, 4 health articles, end of report and cost summary**

![main.py run: articles 3-4 and cost summary](./evidence/screenshots/main_app_run.png)

## 3. Final output
A report with title, source, URL, an OpenAI summary and a Cohere sentiment for each article. Example: "Which Cancer Will We Beat Next?" → Positive (85%), hopeful. Cost summary: 8 requests, 1,552 tokens, $0.0044.

## 4. Failure, limitation, open question
- **Failure:** the first `main.py` run processed only 3 of 4 articles: `'NoneType' object is not subscriptable` ([`evidence/run_main_bug.txt`](./evidence/run_main_bug.txt)). NewsAPI sent `"content": null`. `article.get("content", "")` returns `None` when the key exists with a null value. Fix: `article.get("content") or ""`, plus the test `test_fetch_handles_null_fields`. The provider fallback could not help, because the error was in the input data, before any LLM call.
- **Limitation:** the sentiment depends on who wrote the summary. The Warhammer article was "Positive 85%" from an OpenAI summary and "Neutral 65%" from a Cohere summary. Cohere's output format also changes from run to run (bold list or one sentence).
- **Open question:** the cost is only an estimate. `tiktoken` counts the tokens for Cohere too, and Cohere's real usage numbers in `response.usage` are not used.

## 5. Reusable rule
Use `dict.get(key) or default` for data from external APIs. `.get(key, default)` does not protect you from explicit `null` values.

## Reflection
The hardest part was swapping Anthropic for Cohere. Cohere puts its answer in `response.message.content`, and only the `text` parts should be kept. Mocked tests let me check this without spending API calls. Forcing OpenAI to fail with a wrong key showed that the fallback works. The null-content crash showed that a second provider only protects against provider failures, not against bad input data. Next I would ask Cohere for a fixed JSON format for the sentiment, use the providers' real token counts for cost tracking, and add retries with backoff for 429 errors.
