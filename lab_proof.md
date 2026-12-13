# Lab proof: Two brains, zero single point of failure

## Goal and what I built
Goal: simplify long news reports into short summaries and save reading time, with no single point of failure.
I built a Python pipeline: NewsAPI fetches articles → OpenAI (`gpt-4o-mini`) summarizes → Cohere (`command-r7b-12-2024`) analyzes the sentiment of that summary. Each provider is the fallback for the other.
Files: `config.py`, `news_api.py`, `llm_providers.py`, `summarizer.py`, `main.py`, `test_summarizer.py`. Setup, run steps and cost analysis are in [README.md](README.md).
I used Cohere instead of Anthropic to keep this lab separate from my personal account. The lab allows another provider.

## Evidence
**Run:** `python main.py`, input: category `technology`, `3` articles.
- Output: 3 of 3 articles processed. Each one has `SUMMARY (openai)` and `SENTIMENT (cohere)`.
- Cost: 6 requests, 1,075 tokens (697 input / 378 output), **$0.000216** total. Token counts come from the API `usage` data, not from an estimate.
- Trace: the report prints which provider did each job, so every answer can be traced to its source article (title + URL) and its provider.
- Screenshot: [screenshots/main_app_run.png](screenshots/main_app_run.png)

**Tests:** `python -m pytest test_summarizer.py -v` → **12 passed**, with no real API calls (mocks).
- Fallback is proven by `test_fallback_uses_cohere_when_openai_fails`, `test_fallback_uses_openai_when_cohere_fails` and `test_all_providers_fail_raises_error`. They make one provider fail on purpose and check that the other one answers.
- LLM to LLM handoff is proven by `test_summary_is_passed_to_sentiment_step`: the summary from brain 1 is inside the prompt for brain 2.
- Screenshot: [screenshots/pytest_passed.png](screenshots/pytest_passed.png)

## Reflection
The hardest bug was not in my code. The OpenAI client crashed with `FileNotFoundError` in `ssl.create_default_context`, because conda had set `SSL_CERT_FILE` to a certificate file that does not exist. I found it by reading the traceback from the bottom up and checking `echo $SSL_CERT_FILE`, then fixed it with `unset SSL_CERT_FILE SSL_CERT_DIR`. I also lost time on smaller setup errors: keys not saved in `.env`, and commands run from the wrong folder. I learned to test each part on its own (config → news → LLM → summarizer → app), so when something breaks I know exactly where. Next time I would add caching, so the same headline is never summarized and paid for twice.

## Limitation
The summary can sound correct but change the meaning. I ran the same GTA VI article twice: the first summary said "an **unofficial** port", the second one dropped "unofficial" and reads as if the game is officially out on PC. The model only sees the title, the description and the first 500 characters, not the full article, so it can fill gaps with plausible details. A reader who trusts the summary gets the wrong fact, and the sentiment step then analyzes that wrong summary. A fix would be to check the summary against the source text, or to show the source URL next to every summary (the report already does this).

Other limits: the Cohere trial key allows about 1,000 calls a month, so 500 articles a day needs a paid key. Articles are processed one by one (async is optional and not done yet).

## Rule for my next lab
Test the smallest piece first, and check the terminal prompt shows the right folder before running any command.
