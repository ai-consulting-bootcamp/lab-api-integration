# Lab Proof: Two Brains, Zero Single Point of Failure

## 1. Lab goal and artifact

**Goal:** build a news summarizer that uses two LLM providers, passes the output of one to the other, falls back when a provider fails, tracks costs and respects rate limits.

**Artifact:** the Python app in this repository ([README.md](README.md) for setup and the file map).

**What I changed compared to the lab's starter code:**

| Change | Why |
|---|---|
| Anthropic → **Cohere** (`cohere.ClientV2`, Command A) | Free trial key; allowed by the lab |
| `COHERE_RPM = 20` | Trial key limit is 20 calls per minute |
| NewsAPI `null` fields become `""` | `article['content'][:500]` crashed when NewsAPI sent `null` |
| Both steps use `ask_with_fallback()` | In the starter code, the sentiment step had no backup provider |
| Thread-safe rate limiters (`threading.Lock`) | In async mode, parallel threads could all skip the wait |
| Async without `aiohttp`, using `asyncio.to_thread` | Reuses the sync code; failed articles are printed, not hidden |
| 19 tests instead of 7 | Added config, provider-error, fallback and async tests |

## 2. Input and evidence

**Run:** `PYTHONUTF8=1 python -u main.py | tee main_output.txt`
**Input:** category `business`, `3` articles, async `n`

**Evidence:**
- Full app output: [main_output.txt](main_output.txt), screenshot: [main_app_run.png](main_app_run.png)
- Tests, 19 passed: [pytest_output.txt](pytest_output.txt), screenshot: [pytest_passing.png](pytest_passing.png)

## 3. Final output

3 business articles processed: each summarized by OpenAI and its sentiment analyzed by Cohere (Neutral, Positive, Neutral).
**6 requests, 1,071 tokens, $0.0034, 11.8 s.** Sync and async both took 11.8 s for 3 articles.

## 4. Failure / limitation

- **Hallucination passed from one LLM to the next:** for the Mega Millions article, OpenAI wrote that the ticket was sold "in a location that has not yet been disclosed", but the headline says "See where the winning ticket was sold" (and the URL names Wood River, Illinois). The free NewsAPI plan sends only ~200 characters of content, so the model guessed. Cohere then rated the wrong summary "Positive, 95%".
- **Async gave no speed-up:** the Cohere trial limit (20 calls/min) forces 3 s between calls, so the queue at the rate limiter cancels out the parallel work.
- **Windows problems:** Smart App Control blocked `pytest.exe` (fixed with `python -m pytest`), and piping output caused a `UnicodeEncodeError` for "✓" (fixed with `PYTHONUTF8=1`).

## 5. Reusable rule for the next lab

On Windows, run tools as `python -m <tool>`, and set `PYTHONUTF8=1` before redirecting output to a file. When chaining LLMs, check the first model's output against the source, because the second model can't catch a mistake it never sees.

## Reflection

The hardest part was not the code itself but the environment: replacing Anthropic with Cohere meant reading a different response format, and Windows blocked pytest and broke the output encoding. I solved these by testing each part on its own (config → news → LLMs → summarizer → app) before connecting them. I learned that a fallback only helps if every step uses it, that mocked tests let me check error paths without spending money, and that async only helps when the rate limit isn't the bottleneck. To improve it, I would fetch the full article text instead of the 200-character snippet, add a check that the summary matches the headline, and use a cheaper model for sentiment.

## Rubric coverage

> **Note on rubric item 2:** I used **Cohere instead of Anthropic**. The lab allows this: *"This lab uses OpenAI and Anthropic Claude as examples, but these are suggestions. You can use another LLM provider"* ([instructions.md](instructions.md), "Note on LLM Providers"). Cohere does exactly the role Anthropic had: sentiment analysis and backup provider.

| # | Criterion | Evidence |
|---|---|---|
| 1 | External API + error handling | [news_api.py](news_api.py): errors return `[]`, `null` fields become `""`; 3 tests |
| 2 | Multiple LLM providers | [llm_providers.py](llm_providers.py): OpenAI (summary) + Cohere (sentiment) |
| 3 | Pass output from one LLM to another | [summarizer.py](summarizer.py): OpenAI summary → Cohere sentiment |
| 4 | Fallback logic | `ask_with_fallback()` on both steps; tests `test_fallback_to_cohere_when_openai_fails`, `test_all_providers_fail` |
| 5 | Rate limiting | `_wait_if_needed()`, `_wait_openai()`, `_wait_cohere()` (thread-safe with locks) |
| 6 | Cost tracking | `CostTracker` + daily budget check; cost analysis in [README.md](README.md) |
| 7 | Unit tests | [test_summarizer.py](test_summarizer.py): 19 passed, see [pytest_output.txt](pytest_output.txt) |
| 8 | Environment variables | [config.py](config.py), [.env.example](.env.example); `.env` is ignored by Git |
| 9 | Async (optional) | `AsyncNewsSummarizer` in [summarizer.py](summarizer.py); sync vs async timing in [README.md](README.md) |
| 10–27 | Parts 1–8 and Steps 1–10 | All files from the project structure; each checkpoint was run (outputs above) |