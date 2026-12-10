# Multi-Provider News Summarizer (OpenAI + Cohere)

A resilient news aggregation and analysis pipeline that fetches top headlines via NewsAPI, summarizes articles with **OpenAI (`gpt-4o-mini`)**, analyzes sentiment with **Cohere (`command-a-03-2025`)**, and automatically falls back across providers if an API fails.

## Project Structure

```text
news-summarizer/
├── .env.example        # Environment variable template (safe to commit)
├── .gitignore          # Excludes .env, caches, and logs
├── requirements.txt    # Python dependencies
├── config.py           # Environment loading, model settings, rate limits, validation
├── news_api.py         # Rate-limited NewsAPI client with response normalization
├── llm_providers.py    # OpenAI & Cohere clients, token/cost tracking, fallback logic
├── summarizer.py       # Sync (NewsSummarizer) and async (AsyncNewsSummarizer) pipelines
├── test_summarizer.py  # Pytest unit tests for config, APIs, fallback, and cost tracking
├── main.py             # Interactive CLI entry point
├── README.md           # Setup, usage, architecture, and cost notes
├── lab_proof.md        # Lab evidence, run proof, and reflection
└── screenshots/        # Pytest and main.py execution evidence