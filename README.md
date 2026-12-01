# News Summarizer

A Python CLI tool that fetches news articles from NewsAPI, cleans and deduplicates entries, and generates either a combined news digest or per-article summaries using OpenAI or Cohere with basic rate limiting, fallback support, and cost tracking.

## Project Structure

```text
.
├── .env.example          # Template of required and optional environment variables
├── .gitignore            # Git ignore rules for secrets, caches, and build artifacts
├── config.py             # Environment loading and configuration validation
├── lab_proof.md          # Submission proof, verification evidence, and reflection
├── llm_providers.py      # OpenAI and Cohere providers, rate limiting, and CostTracker
├── main.py               # CLI entry point for fetching and summarizing news
├── news_api.py           # NewsAPI client for top headlines and article search
├── README.md             # Project documentation and usage guide
├── summarizer.py         # Article cleaning/deduplication, summarization, and fallback logic
└── test_summarizer.py    # Unit tests for article preparation, summarization, and providers
