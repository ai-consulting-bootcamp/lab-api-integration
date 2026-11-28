# Lab proof — News Summarizer

This project fetches technology headlines from NewsAPI, summarizes them with OpenAI, and analyzes sentiment with Cohere; the main challenge was supporting two providers while keeping tests safe and inexpensive, so I added mocked unit tests, fallback handling, token/cost tracking, and asynchronous processing, and learned how rate limits and missing configuration affect an API workflow; future improvements include caching results, retrying transient errors, and adding structured JSON output. The verified test input was `pytest -q`, which produced `10 passed`; the application input was category `technology`, `5` articles, and asynchronous processing `y`, producing summaries, sentiment results, and a cost report.

## Evidence

- [Pytest output](py_test_pass.png)
- [Main application run](main_run.png)
- [Configuration](config.py) · [News API client](news_api.py) · [LLM providers](llm_providers.py)
- [Summarizer](summarizer.py) · [CLI entry point](main.py) · [Tests](test_summarizer.py)
- [Dependencies](requirements.txt) · [Environment template](.env.example) · [Setup and cost documentation](README.md)

## Limitation encountered

Live execution requires valid OpenAI, Cohere, and NewsAPI keys, and NewsAPI article content may be truncated. The test suite avoids this limitation by mocking all external API calls.
