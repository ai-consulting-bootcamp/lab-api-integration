# Lab proof: Two brains, zero single point of failure

**Lab:** M2.03 Multi-Provider News Summarizer. OpenAI (`gpt-4o-mini`) summarizes news articles; **Cohere** (`command-a-03-2025`) analyzes the sentiment of each summary and is the fallback provider. Cohere replaces Anthropic (free trial key, allowed by the lab); see [`COHERE-CHANGES.md`](./COHERE-CHANGES.md).

**Code:** [`news-summarizer/`](./news-summarizer/): [`config.py`](./news-summarizer/config.py), [`news_api.py`](./news-summarizer/news_api.py), [`llm_providers.py`](./news-summarizer/llm_providers.py), [`summarizer.py`](./news-summarizer/summarizer.py), [`test_summarizer.py`](./news-summarizer/test_summarizer.py), [`main.py`](./news-summarizer/main.py)
**Full run outputs:** [`evidence/checkpoint_log.md`](./evidence/checkpoint_log.md) · **Setup and cost analysis:** [`README.md`](./README.md)

## Reflection

The hardest part was not the API calls but failures that looked like success: after switching to Cohere, `summarizer.py` still called `ask_anthropic`, and the `except` turned the `AttributeError` into "Unable to analyze sentiment", so the run finished cleanly with 2 requests instead of 4. Later, pasting the template's async code over `summarizer.py` silently removed those fixes again, and `main.py` printed "✓ Processing complete!" when NewsAPI returned 0 articles. I fixed these by checking the request count in every cost summary, making the zero-article case an explicit error, and adding tests that assert the Cohere prompt contains the OpenAI summary. I learned that fallback and error handling need tests of their own (mocked failures, plus a real run with an invalid OpenAI key), that the NewsAPI key belongs in a header because `HTTPError` messages print the full URL, and that threads sharing one client need locks on the rate limiter and cost tracker. Next I would add response caching and a cheaper Cohere model for sentiment, which is about 17× the per-token price of `gpt-4o-mini`.

## CFU check

1. **Lab goal and the artifacts I changed:** a news summarizer that chains two LLM providers with fallback, rate limiting and cost tracking. Changed: all six files in `news-summarizer/` (template code adapted to Cohere, with the fixes listed in the checkpoint log), plus `README.md`, `.env.example` and the evidence log.
2. **One input and the evidence it produced:** `printf 'technology\n5\ny\n' | python main.py` (category `technology`, 5 articles, async). Evidence: 5 articles fetched, 5 OpenAI summaries and 5 Cohere sentiments, `Total requests: 10`, `Total cost: $0.0043` (1,103 input / 575 output tokens); see Checkpoint 6 in the [log](./evidence/checkpoint_log.md).
3. **Final output:** a report per article (title, source, URL, summary, sentiment, e.g. "Overall sentiment: Neutral (65% confidence) … Key emotional tone: Reflective") followed by a cost summary and `✓ Processing complete!`. Tests: `pytest test_summarizer.py -v` → **12 passed**.
4. **One failure or limitation:** async processing is only about 1.7× faster per article (17.3 s for 5 articles vs 11.7 s for 2 in sync), because the Cohere trial key allows 20 calls a minute and the thread-safe rate limiter spaces Cohere calls 3 s apart. The LLM SDK calls are also blocking, so "async" means worker threads (`asyncio.to_thread`), not true async I/O.
5. **One reusable rule:** check the request count in the output, not just whether the run crashed, and commit after every checkpoint that passes.

## Evidence for each rubric row

| Rubric row | Evidence |
|---|---|
| 1. Fetch external API data, handle errors | `news_api.py`; Checkpoint 2 (3 articles; invalid key → handled 401, `[]`); `test_fetch_top_headlines_network_error`; Checkpoint 6 "no articles" error case |
| 2. Multiple LLM providers | `llm_providers.py` (`ask_openai`, `ask_cohere`); Checkpoint 3 |
| 3. Pass one LLM's output to another | `summarizer.summarize_article` (OpenAI summary → Cohere sentiment prompt); Checkpoint 4; `test_summarize_article` asserts the Cohere prompt contains the summary |
| 4. Fallback logic | `ask_with_fallback`; Checkpoint 3 fallback run (OpenAI 401 → `cohere`); `test_fallback_to_cohere`, `test_all_providers_fail` |
| 5. Rate limiting | Per-provider limiters in `llm_providers.py` and `news_api.py`, lock-protected for async; Step 8 timing in the log |
| 6. Cost tracking | `CostTracker` with token counts from the API responses; cost summaries in Checkpoints 3, 4, 6; `test_ask_openai`, `test_ask_cohere`, `test_budget_check`; cost analysis in README |
| 7. Unit tests | `test_summarizer.py`, 12 passed (Checkpoint 5) |
| 8. Environment variables | `config.py` + `.env` (ignored) + `.env.example`; Checkpoint 1 (validated / missing key named) |
| 9. Async (optional) | `AsyncNewsSummarizer`; Step 8 run (5 articles, 10 requests); Checkpoint 6 async run |
| Parts 1–8, Steps 1–10 | Checkpoints 1–6 and Step 8 in the [log](./evidence/checkpoint_log.md); README; this file |

## AI use

I used Claude Code as a lab coach for review and debugging. It reviewed each file against the rubric and ran the checkpoints. At my request it also applied fixes: the Cohere switch and real token counts in `llm_providers.py`, the fixes in `news_api.py`, `summarizer.py` (including the async section and thread locks), `test_summarizer.py` and `main.py`. Each change is listed in the checkpoint log with the reason for it. It also drafted `README.md` and this file from my run outputs. I chose Cohere and provided the change plan (`COHERE-CHANGES.md`). I adapted `config.py` to Cohere myself, set up the keys, ran both Checkpoint 1 cases, decided which fixes to apply, and checked the results.

## Checkpoint evidence

Outputs of every checkpoint run, with the changes made to the template code. All commands run from `news-summarizer/` with the project venv active. (Same content as [`evidence/checkpoint_log.md`](./evidence/checkpoint_log.md).)

### Checkpoint 1: Configuration (`config.py`)

**✅ Checkpoint 1:** Run `python config.py` - it should validate successfully (or tell you which keys are missing).

**Goal:** `python config.py` validates successfully, or names the missing keys.

**Success case**

```
$ python config.py
✓ Configuration validated for development environment
```

**Failure case** (`OPENAI_API_KEY` blanked in `.env`)

```
$ python config.py
Traceback (most recent call last):
  File ".../news-summarizer/config.py", line 52, in <module>
    Config.validate()
    ~~~~~~~~~~~~~~~^^
  File ".../news-summarizer/config.py", line 47, in validate
    raise ValueError(f"Missing required configuration: {', '.join(missing)}")
ValueError: Missing required configuration: OPENAI_API_KEY
```

Result: validation names the missing key and stops the app before any API call is made.

### Checkpoint 2: News API (`news_api.py`)

**✅ Checkpoint 2:** Run `python news_api.py` - it should fetch and display 3 tech news articles.

**Goal:** `python news_api.py` fetches and prints 3 technology headlines.

**Success case**

```
$ python news_api.py
✓ Configuration validated for development environment
✓ Fetched 3 articles from News API

1. EXCLUSIVE: Injustice 3 Story Synopsis Reveals First Game Details - Insider Gaming
   Source: Insider-gaming.com
   URL: https://insider-gaming.com/exclusive-injustice-3-story-synopsis-reveals-first-game-details/

2. Update to the Warhammer 40,000 rules site - Warhammer Community
   Source: Warhammer-community.com
   URL: https://www.warhammer-community.com/articles/hinyh1uu/update-to-the-warhammer-40000-rules-site

3. The best games of 2026, picked by NPR's staff - NPR
   Source: NPR
   URL: https://www.npr.org/2026/12/09/nx-s1-6047514/best-games-2026-npr-gta-zelda
```

**Failure case** (invalid key)

```
$ NEWS_API_KEY=bogus-test-key python news_api.py
✓ Configuration validated for development environment
✗ Error fetching news: 401 Client Error: Unauthorized for url: https://newsapi.org/v2/top-headlines?category=technology&country=us&pageSize=3
```

Result: the error is handled (returns `[]`, no crash), and the key is not in the logged URL because it is sent in the `X-Api-Key` header instead of the query string.

**Fixes made to the template code** (found in code review, applied before the runs above)

| # | Problem in the template | Fix in `news_api.py` | Why it matters |
|---|---|---|---|
| 1 | API key sent as `apiKey` in the query string. On a 401/429, `raise_for_status()` raises an `HTTPError` whose message contains the full URL, and the `except` block prints it. | Key sent in the `X-Api-Key` header; `apiKey` removed from `params`. | The key can no longer leak into terminal output, logs or screenshots (verified with the invalid-key run above). |
| 2 | `article.get("content", "")` returns `None` when NewsAPI sends `"content": null` (the default only applies to a missing key). `article.get("source", {}).get(...)` crashes when `source` is `null`. | `article.get(field) or ""` for every field, `(article.get("source") or {}).get("name") or "Unknown"`, and `data.get("articles") or []`. | Prevents `TypeError: 'NoneType' object is not subscriptable` later in `summarizer.py` (`article['content'][:500]`). |
| 3 | Mixed error handling: a network/HTTP error returned `[]`, but an API-level error (`status != "ok"`) raised a bare `Exception` that the `except RequestException` block did not catch, crashing the caller. | `try` covers only the HTTP call; both error types print a `✗` line and return `[]`. | One consistent contract: callers only need `if articles:` (as `main.py` already does). |

### Checkpoint 3: LLM providers (`llm_providers.py`)

**✅ Checkpoint 3:** Run `python llm_providers.py` - it should test both providers and show cost tracking.

**Goal:** `python llm_providers.py` calls OpenAI and Cohere, runs the fallback path, and shows cost tracking.

**Success case**

```
$ python llm_providers.py
✓ Configuration validated for development environment
Testing OpenAI:
Response: Python is a high-level, interpreted programming language known for its readability, simplicity, and versatility, making it popular for various applications, from web development to data analysis and artificial intelligence.

Testing Cohere:
Response: Python is a high-level, interpreted programming language known for its readability and versatility, widely used for web development, data analysis, artificial intelligence, and automation.

Testing fallback:
Trying OpenAI (primary)...
Provider used: openai
Response: Machine learning is a subset of artificial intelligence that enables systems to learn from data, identify patterns, and make decisions with minimal human intervention.

Total cost: $0.0004
Total requests: 3
```

**Fallback case** (invalid OpenAI key, Cohere should answer)

```
$ OPENAI_API_KEY=bad-test-key python -c "from llm_providers import LLMProviders; r = LLMProviders().ask_with_fallback('What is ML? One sentence.'); print(r['provider']); print(r['response'])"
✓ Configuration validated for development environment
Trying OpenAI (primary)...
✗ Primary provider failed: Error code: 401 - Incorrect API key provided: bad-test-key. You can find your API key at https://platform.openai.com/account/api-keys.
Falling back to secondary provider...
cohere
ML, or Machine Learning, is a subset of artificial intelligence that enables systems to learn and improve from experience automatically without being explicitly programmed.
```

Result: OpenAI rejects the invalid key (401), `ask_with_fallback` catches the error and Cohere answers. The returned provider is `cohere`. Setting the variable on the command line overrides `.env` for this run only, because `load_dotenv()` does not overwrite variables that already exist.

**Changes made to the template code**

| # | Change | Why |
|---|---|---|
| 1 | Anthropic replaced by Cohere: `import cohere`, `cohere.ClientV2(api_key=Config.COHERE_API_KEY)`, `self.cohere_client.chat(model=..., max_tokens=1024, messages=[...])`; all `anthropic` names renamed to `cohere` (`ask_cohere`, `_wait_cohere`, `COHERE_MODEL`, `COHERE_RPM`, provider strings). | Lab runs on a free Cohere trial key instead of Anthropic (see COHERE-CHANGES.md). |
| 2 | Response text read as the joined `part.text` of `response.message.content` where `part.type == "text"`. | Cohere's response shape differs from Anthropic's; reasoning models can also return `thinking` parts. |
| 3 | `PRICING` entry `"command-a-03-2025": {"input": 2.50, "output": 10.00}` replaces the retired Claude model. | Costs are computed for the model actually called. |
| 4 | Token counts taken from the API response (`response.usage.prompt_tokens` / `completion_tokens` for OpenAI, `response.usage.billed_units.input_tokens` / `output_tokens` for Cohere) instead of `tiktoken` estimates. | `tiktoken` does not know Cohere models and fell back to `len(text) // 4`; billed counts make the cost tracking exact. |
| 5 | Removed unused `import os`; bare `except:` in `count_tokens` narrowed to `except KeyError:`; dropped unused `cost = ...` assignments. | Clean code; a bare `except` also swallows `KeyboardInterrupt` and hides real bugs. |

Note: changes 1–4 were applied by the AI assistant at my request; change 5 came from code review.

### Checkpoint 4: Summarizer (`summarizer.py`)

**✅ Checkpoint 4:** Run `python summarizer.py` - it should fetch 2 articles, summarize them with OpenAI, analyze sentiment with Anthropic (Cohere in this version), and show a cost summary.

**Goal:** `python summarizer.py` fetches 2 articles, summarizes each with OpenAI, passes each summary to Cohere for sentiment, and prints a cost summary.

**Run**

```
$ python summarizer.py
✓ Configuration validated for development environment
Fetching news articles...
✓ Fetched 2 articles from News API

Processing 2 articles...

Processing: EXCLUSIVE: Injustice 3 Story Synopsis Reveals First Game Det...
  → Summarizing (OpenAI primary, Cohere fallback)...
Trying OpenAI (primary)...
  ✓ Summary generated by openai
  → Analyzing sentiment with Cohere...
  ✓ Sentiment analyzed

Processing: Update to the Warhammer 40,000 rules site - Warhammer Commun...
  → Summarizing (OpenAI primary, Cohere fallback)...
Trying OpenAI (primary)...
  ✓ Summary generated by openai
  → Analyzing sentiment with Cohere...
  ✓ Sentiment analyzed

================================================================================
NEWS SUMMARY REPORT
================================================================================

1. EXCLUSIVE: Injustice 3 Story Synopsis Reveals First Game Details - Insider Gaming
   Source: Insider-gaming.com | Published: 2026-12-09T10:42:05Z
   URL: https://insider-gaming.com/exclusive-injustice-3-story-synopsis-reveals-first-game-details/

   SUMMARY:
   The upcoming game Injustice 3 has had its story synopsis and initial screenshots leaked, revealing new details about the sequel's narrative direction. Speculation suggests that the game may be showcased at The Game Awards 2026, generating excitement among fans anticipating the next installment in the franchise.

   SENTIMENT:
   Overall sentiment: **Positive**  
Confidence: **95%**  
Key emotional tone: **Excitement**  

The text highlights leaked details and fan anticipation for *Injustice 3*, emphasizing excitement and positive speculation about its reveal at The Game Awards 2026. The tone is upbeat and forward-looking, reflecting enthusiasm for the franchise's future.

   ----------------------------------------------------------------------------

2. Update to the Warhammer 40,000 rules site - Warhammer Community
   Source: Warhammer-community.com | Published: 2026-12-09T10:32:16Z
   URL: https://www.warhammer-community.com/articles/hinyh1uu/update-to-the-warhammer-40000-rules-site

   SUMMARY:
   The Warhammer Community has announced an update to the Munitorum Field Manual, indicating changes to the rules for the Warhammer 40,000 game. This update is part of ongoing efforts by Games Workshop to enhance gameplay and maintain player engagement. Further details about the specific rule changes have yet to be disclosed.

   SENTIMENT:
   Overall sentiment: Neutral (65% confidence). The text presents factual information about an update without expressing explicit approval or disapproval. Key emotional tone: Informative, as it focuses on conveying news and context without emotional bias.

   ----------------------------------------------------------------------------

================================================================================
COST SUMMARY
================================================================================
Total requests: 4
Total cost: $0.0019
Total tokens: 688
  Input: 448
  Output: 240
Average cost per request: $0.000467
================================================================================
```

Result: 2 OpenAI summaries + 2 Cohere sentiment analyses of those summaries = 4 requests. The OpenAI output is the Cohere input (LLM-to-LLM chain).

**Fixes made to the template code** (found in code review, applied by the AI assistant at my request)

| # | Problem in the template | Fix in `summarizer.py` | Why it matters |
|---|---|---|---|
| 1 | Called `ask_anthropic`, which no longer exists after the Cohere switch. The `except` caught the `AttributeError`, so every article silently got "Unable to analyze sentiment" and only 2 requests ran. | Calls `ask_cohere`. | The OpenAI to Cohere chain actually runs (4 requests). |
| 2 | Prints and comments still said "Anthropic". | Updated to "Cohere"; removed the outdated "consider Cohere" note. | Logged output matches what really runs. |
| 3 | Unused `import aiohttp`. | Removed (`asyncio` kept for the optional async step). | Clean imports, as the lab tip asks. |
| 4 | `summary_prompt` was built inside the `try` but used in the `except`. | Prompt built before any provider call. | No `NameError` risk in the fallback path. |
| 5 | Hand-written OpenAI-to-Anthropic fallback duplicated `ask_with_fallback`, and the fallback call itself was unprotected. | Summary uses `self.llm_providers.ask_with_fallback(summary_prompt, primary="openai")` and prints which provider answered. | One fallback implementation; evidence shows the provider used. |

### Checkpoint 5: Unit tests (`test_summarizer.py`)

**✅ Checkpoint 5:** Run `pytest test_summarizer.py -v` - all tests should pass.

**Goal:** `pytest test_summarizer.py -v` passes with every external API mocked (no real network calls).

```
$ pytest test_summarizer.py -v
collecting ... collected 12 items
test_summarizer.py::TestCostTracker::test_track_request PASSED           [  8%]
test_summarizer.py::TestCostTracker::test_get_summary PASSED             [ 16%]
test_summarizer.py::TestCostTracker::test_budget_check PASSED            [ 25%]
test_summarizer.py::TestTokenCounting::test_count_tokens PASSED          [ 33%]
test_summarizer.py::TestNewsAPI::test_fetch_top_headlines PASSED         [ 41%]
test_summarizer.py::TestNewsAPI::test_fetch_top_headlines_network_error PASSED [ 50%]
test_summarizer.py::TestLLMProviders::test_ask_openai PASSED             [ 58%]
test_summarizer.py::TestLLMProviders::test_ask_cohere PASSED             [ 66%]
test_summarizer.py::TestLLMProviders::test_fallback_to_cohere PASSED     [ 75%]
test_summarizer.py::TestLLMProviders::test_all_providers_fail PASSED     [ 83%]
test_summarizer.py::TestNewsSummarizer::test_initialization PASSED       [ 91%]
test_summarizer.py::TestNewsSummarizer::test_summarize_article PASSED    [100%]
============================== 12 passed in 0.65s ==============================
```

Before the fixes: 6 passed, 2 failed (`test_ask_openai`: `TypeError` from a `Mock` token count; `test_summarize_article`: patched `ask_anthropic`, which no longer exists).

**Changes made to the template tests** (found in code review, applied by the AI assistant at my request)

| # | Test | Change | What it proves |
|---|---|---|---|
| 1 | `test_ask_openai` | Mock response gets `usage = Mock(prompt_tokens=10, completion_tokens=5)`; asserts the cost tracker recorded 10/5 tokens. | Token counts come from the API response (rubric row 6). |
| 2 | `test_summarize_article` | Patches `ask_with_fallback` (returns `{"provider": "openai", "response": "Test summary"}`) and `ask_cohere`; asserts the Cohere prompt contains `"Test summary"`. | The first LLM output is the second LLM input (rubric row 3). |
| 3 | `test_get_summary` | Uses `"cohere", "command-a-03-2025"` instead of the retired Claude model. | Tests the pricing actually used. |
| 4 | `test_ask_cohere` (new) | Fake Cohere response with a `thinking` part and a `text` part. | Only text is returned; billed token counts are tracked. |
| 5 | `test_fallback_to_cohere`, `test_all_providers_fail` (new) | OpenAI raises, Cohere answers; then both raise. | Fallback logic and its final error (rubric row 4). |
| 6 | `test_fetch_top_headlines_network_error` (new) | `requests.get` raises `ConnectionError`. | API errors are handled gracefully: `[]`, no crash (rubric row 1). |

Note: tests still need the keys in `.env` because `config.py` validates on import; no test calls a real API.

### Step 8 (optional): Async processing (`AsyncNewsSummarizer` in `summarizer.py`)

**Goal:** process 5 articles concurrently (max 3 at a time) with the same OpenAI to Cohere chain, rate limits and cost tracking.

```
$ python summarizer.py --async
✓ Configuration validated for development environment
Fetching news articles...
✓ Fetched 5 articles from News API

Processing 5 articles concurrently...

Processing: EXCLUSIVE: Injustice 3 Story Synopsis Reveals First Game Det...
  → Summarizing (OpenAI primary, Cohere fallback)...
Trying OpenAI (primary)...

Processing: Update to the Warhammer 40,000 rules site - Warhammer Commun...
  → Summarizing (OpenAI primary, Cohere fallback)...
Trying OpenAI (primary)...

Processing: The best games of 2026, picked by NPR's staff - NPR...
  → Summarizing (OpenAI primary, Cohere fallback)...
Trying OpenAI (primary)...
  ✓ Summary generated by openai
  → Analyzing sentiment with Cohere...
  ✓ Summary generated by openai
  → Analyzing sentiment with Cohere...
  ✓ Summary generated by openai
  → Analyzing sentiment with Cohere...
  ✓ Sentiment analyzed

Processing: IIS2Bleed: Researchers Turn 7.5-Rated Windows Flaw Into Unau...
  → Summarizing (OpenAI primary, Cohere fallback)...
Trying OpenAI (primary)...
  ✓ Summary generated by openai
  → Analyzing sentiment with Cohere...
  ✓ Sentiment analyzed

Processing: Minecraft's 'Deep Freeze' Content Drop Adds Two Welcome Upda...
  → Summarizing (OpenAI primary, Cohere fallback)...
Trying OpenAI (primary)...
  ✓ Summary generated by openai
  → Analyzing sentiment with Cohere...
  ✓ Sentiment analyzed
  ✓ Sentiment analyzed
  ✓ Sentiment analyzed

================================================================================
NEWS SUMMARY REPORT
================================================================================

1. EXCLUSIVE: Injustice 3 Story Synopsis Reveals First Game Details - Insider Gaming
   Source: Insider-gaming.com | Published: 2026-12-09T10:42:05Z
   URL: https://insider-gaming.com/exclusive-injustice-3-story-synopsis-reveals-first-game-details/

   SUMMARY:
   Insider Gaming has revealed exclusive details about the much-anticipated Injustice 3, including its story synopsis and the game's direction, along with the first screenshots. The announcement suggests that the game may be showcased at The Game Awards 2026, generating excitement among fans of the series.

   SENTIMENT:
   Overall sentiment: **Positive**  
Confidence: **95%**  
Key emotional tone: **Excitement**  

The text highlights exclusive details, anticipation, and fan excitement, clearly conveying a positive sentiment. The mention of "much-anticipated" and "generating excitement" reinforces the upbeat tone.

   ----------------------------------------------------------------------------

2. Update to the Warhammer 40,000 rules site - Warhammer Community
   Source: Warhammer-community.com | Published: 2026-12-09T10:32:16Z
   URL: https://www.warhammer-community.com/articles/hinyh1uu/update-to-the-warhammer-40000-rules-site

   SUMMARY:
   The Warhammer Community has announced updates to the Munitorum Field Manual, signaling changes to the Warhammer 40,000 rules site. These modifications will enhance gameplay and user experience within the Warhammer 40,000 community. Further details about the specific changes are likely to follow in future communications.

   SENTIMENT:
   Overall sentiment: Positive (85% confidence).  
Key emotional tone: Optimistic.  

The text highlights enhancements to gameplay and user experience, using positive language like "enhance" and "signaling changes," which conveys a forward-looking, hopeful tone. The anticipation of further details adds to the optimistic sentiment.

   ----------------------------------------------------------------------------

3. The best games of 2026, picked by NPR's staff - NPR
   Source: NPR | Published: 2026-12-09T10:00:00Z
   URL: https://www.npr.org/2026/12/09/nx-s1-6047514/best-games-2026-npr-gta-zelda

   SUMMARY:
   NPR staff highlighted their favorite games of 2026, a year notably marked by the groundbreaking release of Grand Theft Auto VI, which set numerous records and is poised to become one of the most profitable entertainment products ever. Despite the overwhelming focus on GTA VI, 2026 also showcased a variety of other notable games that garnered praise from the staff.

   SENTIMENT:
   Overall sentiment: Positive (85% confidence).  
Key emotional tone: Enthusiastic.  

The text highlights achievements and praise, focusing on groundbreaking releases and staff appreciation, which conveys a clear positive sentiment with an enthusiastic tone.

   ----------------------------------------------------------------------------

4. IIS2Bleed: Researchers Turn 7.5-Rated Windows Flaw Into Unauthenticated RCE on IIS Servers - The Hacker News
   Source: Internet | Published: 2026-12-09T07:04:00Z
   URL: https://thehackernews.com/2026/12/iis2bleed-researchers-turn-75-rated.html

   SUMMARY:
   Researchers have exploited a high-severity vulnerability in Microsoft IIS, designated as IIS2Bleed (CVE-2026-145705), which pertains to a memory leak in Windows. This flaw can expose ASP.NET keys and potentially allow for unauthenticated remote code execution under specific conditions. Microsoft has since released a patch to address the issue.

   SENTIMENT:
   **Overall sentiment:** Neutral  
**Confidence:** 95%  
**Key emotional tone:** Informative  

The text is factual and objective, reporting on a vulnerability and its resolution without expressing positive or negative emotions. The focus is on technical details and actions taken, maintaining a neutral tone throughout.

   ----------------------------------------------------------------------------

5. Minecraft's 'Deep Freeze' Content Drop Adds Two Welcome Updates On Switch 2 - Nintendo Life
   Source: Nintendo Life | Published: 2026-12-09T06:55:00Z
   URL: https://www.nintendolife.com/news/2026/12/minecrafts-deep-freeze-content-drop-adds-two-welcome-updates-on-switch-2

   SUMMARY:
   Minecraft's recent 'Deep Freeze' content drop introduces two significant updates for the Switch 2: a new ice cave biome and a Mouse Mode feature for enhanced gameplay. Additionally, players will benefit from increased storage capacity for world data, improving their gaming experience during the holiday season.

   SENTIMENT:
   Overall sentiment: Positive (95% confidence).  
Key emotional tone: Enthusiastic.  

The text highlights new features and improvements in Minecraft, emphasizing enhanced gameplay and benefits for players, which conveys a clear positive sentiment. The mention of "holiday season" further adds a cheerful tone.

   ----------------------------------------------------------------------------

================================================================================
COST SUMMARY
================================================================================
Total requests: 10
Total cost: $0.0047
Total tokens: 1,711
  Input: 1,100
  Output: 611
Average cost per request: $0.000468
================================================================================
Async processing time for 5 articles: 17.3s
```

Result: 5 articles, 10 requests (5 OpenAI summaries + 5 Cohere sentiments), no failures. For comparison, the sync run (`python summarizer.py`) took 11.7s for 2 articles (about 5.9s per article); the async run took 17.3s for 5 articles (about 3.5s per article). The speed-up is limited on purpose: the Cohere trial allows 20 calls/minute, so the rate limiter spaces Cohere calls 3s apart even when 3 threads are running.

**Changes made** (found in code review, applied by the AI assistant at my request)

| # | Change | Why |
|---|---|---|
| 0 | Restored the Step 7 fixes in `NewsSummarizer.summarize_article` after pasting the template async code had overwritten the file. | The pasted template brought back `ask_anthropic` calls, which silently failed (5 requests instead of 10). |
| 1 | `llm_providers.py`: `threading.Lock` in `CostTracker` (around `total_cost` and `requests`) and one lock per provider around the rate-limiter read/sleep/write. | `asyncio.to_thread` runs articles in parallel threads that share one `LLMProviders` object; without locks two threads could pass the rate limiter together or lose a cost update. |
| 2 | `process_articles_async` prints each failed article with its error before filtering. | Failures were dropped silently from the report. |
| 3 | One `if __name__ == "__main__":` block: `python summarizer.py` runs the sync demo (Checkpoint 4), `python summarizer.py --async` runs the async demo. | The pasted code removed the sync demo and left only a `pass`. |
| 4 | `test_async` renamed to `run_async_demo` (plus `run_sync_demo`). | A `test_` name looks like a pytest test but is not one. |
| 5 | Both demos print their processing time (`time.perf_counter()`). | Evidence for the sync vs async comparison. |

Tests after these changes: `pytest test_summarizer.py` still 12 passed.

### Checkpoint 6: Main application (`main.py`)

**✅ Checkpoint 6:** Run `python main.py` - the interactive application should fetch and process news articles.

**Goal:** the interactive app processes 3–5 articles, in sync mode and in async mode.

**Sync run** (inputs: `technology`, `3`, `n`)

```
$ printf 'technology\n3\nn\n' | python main.py
✓ Configuration validated for development environment
================================================================================
NEWS SUMMARIZER - Multi-Provider Edition
================================================================================

Enter news category (business/entertainment/general/health/science/sports/technology): How many articles to process? (1-10): Use async processing? (y/n): 
Fetching 3 articles from category: technology
✓ Fetched 3 articles from News API

Processing 3 articles...

Processing: I Went To A 'Parents Should Know Before You Buy GTA 6' Talk ...
  → Summarizing (OpenAI primary, Cohere fallback)...
Trying OpenAI (primary)...
  ✓ Summary generated by openai
  → Analyzing sentiment with Cohere...
  ✓ Sentiment analyzed

Processing: Critical ASP.NET NemesIIS Flaw Draws Exploitation Attempts J...
  → Summarizing (OpenAI primary, Cohere fallback)...
Trying OpenAI (primary)...
  ✓ Summary generated by openai
  → Analyzing sentiment with Cohere...
  ✓ Sentiment analyzed

Processing: EXCLUSIVE: Injustice 3 Story Synopsis Reveals First Game Det...
  → Summarizing (OpenAI primary, Cohere fallback)...
Trying OpenAI (primary)...
  ✓ Summary generated by openai
  → Analyzing sentiment with Cohere...
  ✓ Sentiment analyzed

================================================================================
NEWS SUMMARY REPORT
================================================================================

1. I Went To A 'Parents Should Know Before You Buy GTA 6' Talk This Weekend - Kotaku
   Source: Kotaku | Published: 2026-12-09T13:00:22Z
   URL: https://kotaku.com/i-went-to-a-parents-should-know-before-you-buy-gta-6-talk-2001006171

   SUMMARY:
   In a recent Kotaku article, the author attended a talk aimed at educating parents about Grand Theft Auto VI (GTA 6) and the controversies surrounding video game content. Reflecting on their own experiences with similar themes in school projects, they highlight the ongoing debates about censorship and the responsibilities of parents in guiding their children's gaming choices. The article underscores the cyclical nature of these discussions as new games continue to spark concern.

   SENTIMENT:
   Overall sentiment: Neutral (65% confidence). The text presents a balanced view, discussing controversies and debates without expressing strong positive or negative opinions. Key emotional tone: Reflective, as the author considers personal experiences and the recurring nature of the discussions.

   ----------------------------------------------------------------------------

2. Critical ASP.NET NemesIIS Flaw Draws Exploitation Attempts Just Hours After Disclosure - The Hacker News
   Source: Internet | Published: 2026-12-09T11:26:00Z
   URL: https://thehackernews.com/2026/12/critical-aspnet-nemesiis-flaw-draws.html

   SUMMARY:
   A critical vulnerability in ASP.NET, identified as CVE-2026-142748, has led to 126 reported attempts at exploitation within just 24 hours of its disclosure. Fortunately, there have been no confirmed cases of successful exploitation so far. The urgency surrounding this flaw highlights the importance of patching and securing systems quickly.

   SENTIMENT:
   **Overall sentiment:** Neutral  
**Confidence:** 95%  
**Key emotional tone:** Cautious urgency  

The text presents a balanced view, acknowledging the severity of the vulnerability and the urgency to act, while noting no successful exploitations. The tone is factual and focused on proactive measures, avoiding alarmism.

   ----------------------------------------------------------------------------

3. EXCLUSIVE: Injustice 3 Story Synopsis Reveals First Game Details - Insider Gaming
   Source: Insider-gaming.com | Published: 2026-12-09T10:42:05Z
   URL: https://insider-gaming.com/exclusive-injustice-3-story-synopsis-reveals-first-game-details/

   SUMMARY:
   Insider Gaming has leaked the first details and screenshots of the highly anticipated game Injustice 3, revealing its story synopsis and the direction of the new sequel. Speculation suggests that the game might make an appearance at The Game Awards 2026.

   SENTIMENT:
   Overall sentiment: **Positive**  
Confidence: **95%**  
Key emotional tone: **Excitement**  

The text conveys enthusiasm about leaked details and anticipation for *Injustice 3*, with speculation about its reveal at The Game Awards 2026 adding to the positive and eager tone.

   ----------------------------------------------------------------------------

================================================================================
COST SUMMARY
================================================================================
Total requests: 6
Total cost: $0.0029
Total tokens: 1,050
  Input: 668
  Output: 382
Average cost per request: $0.000478
================================================================================

✓ Processing complete!
```

**Async run** (inputs: `technology`, `5`, `y`)

```
$ printf 'technology\n5\ny\n' | python main.py
✓ Configuration validated for development environment
================================================================================
NEWS SUMMARIZER - Multi-Provider Edition
================================================================================

Enter news category (business/entertainment/general/health/science/sports/technology): How many articles to process? (1-10): Use async processing? (y/n): 
Fetching 5 articles from category: technology
✓ Fetched 5 articles from News API

Processing 5 articles concurrently...

Processing: I Went To A 'Parents Should Know Before You Buy GTA 6' Talk ...
  → Summarizing (OpenAI primary, Cohere fallback)...
Trying OpenAI (primary)...

Processing: Critical ASP.NET NemesIIS Flaw Draws Exploitation Attempts J...
  → Summarizing (OpenAI primary, Cohere fallback)...
Trying OpenAI (primary)...

Processing: EXCLUSIVE: Injustice 3 Story Synopsis Reveals First Game Det...
  → Summarizing (OpenAI primary, Cohere fallback)...
Trying OpenAI (primary)...
  ✓ Summary generated by openai
  → Analyzing sentiment with Cohere...
  ✓ Summary generated by openai
  → Analyzing sentiment with Cohere...
  ✓ Summary generated by openai
  → Analyzing sentiment with Cohere...
  ✓ Sentiment analyzed

Processing: Update to the Warhammer 40,000 rules site - Warhammer Commun...
  → Summarizing (OpenAI primary, Cohere fallback)...
Trying OpenAI (primary)...
  ✓ Summary generated by openai
  → Analyzing sentiment with Cohere...
  ✓ Sentiment analyzed

Processing: The best games of 2026, picked by NPR's staff - NPR...
  → Summarizing (OpenAI primary, Cohere fallback)...
Trying OpenAI (primary)...
  ✓ Summary generated by openai
  → Analyzing sentiment with Cohere...
  ✓ Sentiment analyzed
  ✓ Sentiment analyzed
  ✓ Sentiment analyzed

================================================================================
NEWS SUMMARY REPORT
================================================================================

1. I Went To A 'Parents Should Know Before You Buy GTA 6' Talk This Weekend - Kotaku
   Source: Kotaku | Published: 2026-12-09T13:00:22Z
   URL: https://kotaku.com/i-went-to-a-parents-should-know-before-you-buy-gta-6-talk-2001006171

   SUMMARY:
   The article discusses a recent event titled "Parents Should Know Before You Buy GTA 6," highlighting the ongoing concerns about video game content and its impact on youth. The author reflects on their own experiences with censorship during school projects, drawing parallels to current debates surrounding video games like Grand Theft Auto 6. The talk emphasized the need for parental awareness regarding the game's themes and potential effects on children.

   SENTIMENT:
   Overall sentiment: Neutral (65% confidence). The text presents a balanced discussion of concerns and reflections without expressing strong positive or negative emotions. Key emotional tone: Reflective and informative.

   ----------------------------------------------------------------------------

2. Critical ASP.NET NemesIIS Flaw Draws Exploitation Attempts Just Hours After Disclosure - The Hacker News
   Source: Internet | Published: 2026-12-09T11:26:00Z
   URL: https://thehackernews.com/2026/12/critical-aspnet-nemesiis-flaw-draws.html

   SUMMARY:
   A critical vulnerability in ASP.NET, identified as CVE-2026-142748, attracted 126 exploitation attempts just hours after it was disclosed, though no successful exploits have been confirmed. The rapid response to the vulnerability highlights its significance and the urgent need for organizations to patch their systems. Security experts are advising users to prioritize updates to mitigate potential risks.

   SENTIMENT:
   Overall sentiment: **Neutral**  
Confidence: **95%**  
Key emotional tone: **Urgency**  

The text presents factual information about a vulnerability and its implications without expressing positive or negative emotions, maintaining a neutral tone. The emphasis on rapid response and the need for urgent action introduces a sense of urgency.

   ----------------------------------------------------------------------------

3. EXCLUSIVE: Injustice 3 Story Synopsis Reveals First Game Details - Insider Gaming
   Source: Insider-gaming.com | Published: 2026-12-09T10:42:05Z
   URL: https://insider-gaming.com/exclusive-injustice-3-story-synopsis-reveals-first-game-details/

   SUMMARY:
   Insider Gaming has leaked initial details about Injustice 3, including the game's story synopsis and some screenshots, suggesting a new direction for the sequel. The announcement of the game has sparked speculation that it may be showcased at The Game Awards 2026.

   SENTIMENT:
   Overall sentiment: **Positive**  
Confidence: **90%**  
Key emotional tone: **Excitement**  

The text conveys enthusiasm about the leaked details and speculation surrounding *Injustice 3*, highlighting anticipation and interest in the game's new direction and potential showcase.

   ----------------------------------------------------------------------------

4. Update to the Warhammer 40,000 rules site - Warhammer Community
   Source: Warhammer-community.com | Published: 2026-12-09T10:32:16Z
   URL: https://www.warhammer-community.com/articles/hinyh1uu/update-to-the-warhammer-40000-rules-site

   SUMMARY:
   The Warhammer Community has announced updates to the Munitorum Field Manual, which outlines changes to the Warhammer 40,000 rules. These changes aim to enhance gameplay and provide players with updated guidelines and information. Further details regarding the updates were not specified in the summary.

   SENTIMENT:
   Overall sentiment: Neutral (65% confidence). The text reports factual information about updates without expressing positive or negative opinions. Key emotional tone: Informative, as it focuses on conveying news and changes without emotional bias.

   ----------------------------------------------------------------------------

5. The best games of 2026, picked by NPR's staff - NPR
   Source: NPR | Published: 2026-12-09T10:00:00Z
   URL: https://www.npr.org/2026/12/09/nx-s1-6047514/best-games-2026-npr-gta-zelda

   SUMMARY:
   NPR staff highlight their favorite games of 2026, a year largely dominated by the groundbreaking release of Grand Theft Auto VI, which is poised to become one of the most profitable entertainment products ever. While GTA VI captured significant industry focus, the article acknowledges other notable games that made an impact throughout the year.

   SENTIMENT:
   Overall sentiment: Positive (85% confidence). The text highlights achievements and success, particularly for Grand Theft Auto VI, with words like "groundbreaking," "profitable," and "notable," conveying admiration and enthusiasm. Key emotional tone: Admiration.

   ----------------------------------------------------------------------------

================================================================================
COST SUMMARY
================================================================================
Total requests: 10
Total cost: $0.0043
Total tokens: 1,678
  Input: 1,103
  Output: 575
Average cost per request: $0.000428
================================================================================

✓ Processing complete!
```

**Error cases**

```
$ printf 'xyz123\nabc\nn\n' | python main.py
✗ Unknown category 'xyz123'. Valid options: business, entertainment, general, health, science, sports, technology
  Using 'technology' instead.
Fetching 3 articles from category: technology        (non-numeric count "abc" falls back to 3)
...

$ printf 'technology\n1\nn\n' | NEWS_API_KEY=bad python main.py
✗ Error fetching news: 401 Client Error: Unauthorized for url: https://newsapi.org/v2/top-headlines?category=technology&country=us&pageSize=1

✗ No articles found for 'technology'. Check the category or your NewsAPI key.
```

Result: sync run 3 articles / 6 requests, async run 5 articles / 10 requests, both end with `✓ Processing complete!`. Bad input falls back safely; no articles now reports an error instead of a false success.

**Changes made to the template code** (found in code review, applied by the AI assistant at my request)

| # | Problem in the template | Fix in `main.py` | Why it matters |
|---|---|---|---|
| 1 | With 0 articles (bad category, bad key, no network) the app skipped processing but still printed `✓ Processing complete!`. | Prints `✗ No articles found for '<category>'...` and exits with status 1. | Failures are no longer reported as success. |
| 2 | Bare `except:` around `int(num_articles)`. | `except ValueError:`. | Only bad numbers fall back to 3; Ctrl+C is not swallowed. |
| 3 | Category not validated. | Checked against NewsAPI's 7 categories (`VALID_CATEGORIES`); unknown input prints the options and falls back to `technology`. | Typos are caught before any API call. |
| 4 | `input()` prompts were outside the `try`, so Ctrl+C there gave a traceback. | Prompts moved inside the `try` that handles `KeyboardInterrupt`. | Clean exit at any point. |
| 5 | Article fetching duplicated in the sync and async branches. | One fetch; only the processing branches. | Less code, same behaviour. |

Tests after these changes: `pytest test_summarizer.py` still 12 passed.
