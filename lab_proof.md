# Lab Proof: Two brains, zero single point of failure

## 1. Goal and artifact

**Goal:** Build a news summarizer with no single point of failure: OpenAI summarizes, a second LLM (Cohere) analyzes sentiment, and if OpenAI fails, Cohere takes over. It also tracks cost, limits request rates, and has tests.

**Artifact:** The `lab-api-integration` project (`main.py`, `llm_providers.py`, `summarizer.py`, `news_api.py`, `config.py`, `test_summarizer.py`, `README.md`, `.env.example`).

## 2. One input and run, with evidence

**Input:** `python main.py` with category `technology`, 3 articles, async `n`.

**Evidence:** `run_output.txt`. It fetched 3 real articles from NewsAPI, summarized each with OpenAI, and ran sentiment with Cohere on each. Every step printed ✓. I ran it twice and got identical cost numbers. I also ran async mode (`y`) with the same input. The steps overlapped and the output lines interleaved, as expected (`async_output.txt`).

Other evidence: `pytest_output.txt` (29 passed), `fallback_output.txt` (OpenAI 404, then Cohere fallback), `single_article_output.txt`, plus screenshots.

## 3. Final output

The report has, per article: title, source, date, URL, a 2-3 sentence summary, and a sentiment (positive, about 95% confidence for two articles, about 90% for the third). Cost summary of the 3-article run:

- Total requests: 6
- Total tokens: 1,139 (696 input, 443 output)
- Total cost: about $0.00015, average $0.000025 per request
- Daily budget: $5.00

Estimate for 500 articles per day: about $0.025/day. That is because `gpt-4o-mini` is cheap and Cohere is free on the trial key.

## 4. One failure or limitation
**Failure:** My first `pytest` run had 3 failed tests and 26 passed. The error was `'LLMProviders' object has no attribute 'ask_Cohere'`. A find-and-replace in `summarizer.py` had changed `ask_anthropic` to `ask_Cohere` with a capital C. Python names are case-sensitive, so the call failed. The app did not crash. `summarize_article()` caught the error and returned "Unable to analyze sentiment", so the bug was invisible in a normal run and only the tests showed it. I fixed it with `sed -i '' 's/ask_Cohere/ask_cohere/g' summarizer.py`. The second run gave `29 passed` (see `pytest_output.txt`).

**Limitation:** I use a free Cohere trial key. It allows 20 chat requests per minute and 1,000 calls per month, and it is not permitted for commercial use. That is enough for this lab, but not for the 500+ articles per day in the scenario.

**Unanswered question:** In the fallback run, the Cohere summary contained a joined word ("sequel’snarrative"). I did not find out whether the model or my text-joining code caused it.

## 5. One reusable rule
After a bulk find-and-replace, run the tests before anything else, and give every fallback path its own test, because a fallback can hide a bug instead of showing it.

## Reflection
I built a news summarizer that uses OpenAI for summaries and Cohere for sentiment, with fallback, cost tracking and rate limits. The main challenges were avoiding a paid Anthropic account, a wrong-case method name, and proving that the fallback really works. I switched the sentiment step to a free Cohere trial key, which the lab allows. I found the method-name bug with the tests, and I proved the fallback by running with `OPENAI_MODEL=not-a-real-model`, which gave a 404 from OpenAI and a finished report from Cohere (see `fallback_output.txt`). I also fixed two problems in the starter code: NewsAPI can return `null` for article content, which crashed the summarizer, and the configuration was validated on import, which made the tests need real keys. I learned that mocks let me test every boundary (configuration, news, LLM, summarizer) without paying for API calls, and that error handling can make bugs quieter, not just safer. For improvement, I would use truly async API clients and a thread-safe rate limiter so the async mode is actually faster, and I would add caching so the same article is never processed twice.
