# News Summarizer: two AI providers, one fallback

## What it does
It fetches top news headlines from NewsAPI. OpenAI (gpt-4o-mini) writes a 2 to 3 sentence summary. Cohere (command-a-03-2025) analyzes the sentiment. If OpenAI fails, Cohere writes the summary too. It tracks the cost of every request and stops at a daily budget.

## Setup
1. Python 3.10 or newer.
2. `python3 -m pip install -r requirements.txt`
3. Copy `.env.example` to `.env` and add your keys: `OPENAI_API_KEY`, `COHERE_API_KEY`, `NEWS_API_KEY`. Never commit `.env`.
4. Check the setup: `python3 config.py`

## Run
- App: `python3 main.py` (category, number of articles, async y/n)
- Tests: `python3 -m pytest test_summarizer.py -v`

## Example output
Article: "EXCLUSIVE: Injustice 3 Story Synopsis Reveals First Game Details" (Insider Gaming)
Summary: Insider Gaming has revealed exclusive details about Injustice 3, including early screenshots and a synopsis that outlines the game's direction.
Sentiment: Positive (95% confidence), tone: excitement.

## Cost analysis
One run with 3 articles: 6 requests, 2,522 tokens (2,153 input, 369 output), $0.0065. That is about $0.0022 per article, or about $1.08 for 500 articles a day at production prices. The default daily budget is $5.00 in `.env`. The Cohere trial key is free and limited to 20 chat calls per minute, so the app waits between calls. Token numbers come from the API replies, not from estimates.

## Notes and limits
- The async mode uses threads, not true async.
- Cohere sentiment text contains markdown stars.
- The fallback is tested with mocks. It was not triggered in a live run.
- If NewsAPI sends empty fields, they become empty strings.

## File map
- `config.py`: loads and checks the keys and settings
- `news_api.py`: fetches headlines from NewsAPI
- `llm_providers.py`: OpenAI and Cohere calls, rate limits, cost tracker, fallback
- `summarizer.py`: summary, sentiment and report
- `main.py`: the interactive app
- `test_summarizer.py`: 14 tests with mocks
- `lab_proof.md`: lab proof
- `pytest_results.png`, `main_run_before_fix.png`, `main_run_after_fix.png`: evidence