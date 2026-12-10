# Lab proof: Two brains, zero single point of failure

Entry point for the reviewer. Setup, file map and cost analysis are in [`README.md`](./README.md).

## 1. Lab goal and artifact

**Goal:** a news summarizer that uses two LLM providers, passes one model's output to the other, falls back when a provider fails, respects rate limits and tracks costs.

**Artifact:** the Python app in this repo: [`config.py`](./config.py), [`news_api.py`](./news_api.py), [`llm_providers.py`](./llm_providers.py), [`summarizer.py`](./summarizer.py), [`main.py`](./main.py) and [`test_summarizer.py`](./test_summarizer.py). I started from the lab templates and changed them where they failed or were unsafe. Every change is commented in the code and listed in the README.

## 2. One run and its evidence

**Command:** `python main.py`
**Input:** category `technology`, `5` articles, async `y`.
**Evidence:** [`evidence/06_main_app_5_articles_async.txt`](./evidence/06_main_app_5_articles_async.txt)

- NewsAPI returned 5 articles.
- Every summary was made by OpenAI (`SUMMARY (openai)`), and that summary was passed to Claude (`SENTIMENT (anthropic)`).
- 10 requests, 2,359 tokens, **$0.000643** in total: OpenAI $0.000277, Anthropic $0.000366.
- 5/5 articles in **7.8 seconds**, max 3 at a time.

Other checkpoints: [config](./evidence/01_config_check.txt) · [NewsAPI](./evidence/02_news_api_check.txt) · [both providers](./evidence/03_llm_providers_check.txt) · [summarizer, sync](./evidence/04_summarizer_sync_2_articles.txt) · [tests, 23 passed](./evidence/05_pytest_23_passed.txt).

**Fallback proof:** both providers worked during the real runs, so I proved the fallback with tests instead of breaking a key: `test_fallback_when_openai_fails`, `test_fallback_when_anthropic_fails`, `test_both_providers_fail`, `test_no_fallback_when_budget_exceeded` and `test_sentiment_falls_back_to_openai` all pass.

## 3. Final output

Example from the run above:

> **Critical ASP.NET NemesIIS Flaw Draws Exploitation Attempts Just Hours After Disclosure** (The Hacker News)
> **Summary (OpenAI):** A critical vulnerability in ASP.NET, identified as CVE-2026-142748, was reported to have attracted 126 attempts at exploitation within just 24 hours of its disclosure. Despite the high number of attempts, there have been no confirmed cases of successful exploitation so far.
> **Sentiment (Claude):** Negative (leaning concerned), with a mitigating note. Confidence: 80%.

## 4. Failures and limitations I hit

- **Missing keys:** my first `python config.py` stopped with `Missing required configuration: ANTHROPIC_API_KEY, NEWS_API_KEY`, because `.env` wasn't saved. The validation worked as intended ([evidence](./evidence/01_config_check.txt)).
- **Template problems found before they hit:** the Claude model in the template is retired. The NewsAPI key travelled in the URL, which error messages print. A budget error triggered a fallback to the other provider, which spends more.
- **Main limitation, inconsistent sentiment:** the same article got different confidence scores in different runs (ASP.NET: 85%, 85%, 90%, 80%), and the answer format varied ([evidence](./evidence/07_sentiment_consistency.md)).

## 5. Reusable rule for my next lab

Before running a template, read every line that touches **secrets, money or external models** (keys, prices, budgets, model names), and check them against the provider's current docs.

## Reflection

The hardest part wasn't connecting two APIs. It was noticing where the template was wrong or unsafe: a retired model name, an API key that would appear in error messages, and a fallback that kept spending money after the budget ran out. I solved them one module at a time, running each checkpoint before moving on, and wrote tests for the failure paths, since both providers worked during my real runs. I learned that "cheaper per token" isn't the same as "cheaper per call": Claude Haiku has lower prices, but it cost more here because its answers were longer. I also learned that LLM sentiment varies between runs. To improve it, I'd use `temperature=0` and a JSON output format for sentiment, make the async path thread-safe, and pick a news API whose paid plan fits production volume.
