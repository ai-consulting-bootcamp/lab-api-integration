# Lab proof: Two brains, zero single point of failure

## 1. Goal and artifact changed
The goal was a news summarizer that does not break when one AI provider fails. I built the project in `lab-api-integration`. OpenAI writes the summary. Cohere checks the sentiment and is the backup if OpenAI fails. The main files are `config.py`, `news_api.py`, `llm_providers.py`, `summarizer.py`, `test_summarizer.py` and `main.py`. I swapped Anthropic for Cohere, as the lab allows. I used AI to explain and draft the code. I ran every checkpoint myself and fixed the errors I hit.

## 2. One run and the evidence
Input: `python3 main.py`, category `technology`, 3 articles, async `n`.
Evidence: `main_run_after_fix.png` shows the report and the cost summary. `pytest_results.png` shows 14 tests passed.

## 3. Final output
All 3 articles got a summary and a sentiment. The cost summary says 6 requests, $0.0065 in total and 2,522 tokens (2,153 input, 369 output). That is about $0.0022 per article.

## 4. One failure
In my first run, one article failed with `'NoneType' object is not subscriptable`. NewsAPI sent `content: null` for the ASP.NET article. My code only used a default when the field was missing, so `None` reached `summarizer.py`. The evidence is `main_run_before_fix.png`. I fixed it in `news_api.py` with `article.get("content") or ""` and added the test `test_fetch_handles_null_content`. One limit is still open. I tested the fallback to Cohere only with a mock in `test_fallback_to_cohere`. I did not see it happen in a live run. Cohere also returns markdown stars in the sentiment text.

## 5. One reusable rule
Never trust that an API field exists and has a value. Use `or ""` and write a test for the empty case.

## Reflection
The hardest part was setup. I lost time on `python-dotenv` in the wrong environment, empty files and typing code into the Python prompt. The best moment was the real failure in the first run, because the test I wrote after it now protects the code. I learned that a fallback is only useful if you test it, and that cost tracking is easy when the API gives exact token numbers. Next time I want to run the fallback live by using a wrong OpenAI key on purpose. I would also add retries and clean the markdown out of the sentiment text.