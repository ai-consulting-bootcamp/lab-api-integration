# Two brains, zero single point of failure

**Track:** Module 2 — API integration · **When:** Week 3, Day 2 · **Status:** Required

This repository contains everything you need for this lab.

## Files

- [`instructions.md`](./instructions.md) — the lab instructions
- [`rubric.md`](./rubric.md) — how your submission is graded; this is what the AI reviewer checks your PR against

## How to complete this lab

1. **Fork** this repository.
2. Do the work described in `instructions.md`, committing to your fork.
3. Open a **pull request** back into this repository.
4. You'll receive **AI feedback** on your PR based on `rubric.md`. Address any blocking feedback and push updates to the same PR.

## Submission hygiene

- Keep this repository scoped to this lab only — no unrelated projects or personal files.
- Use clear, descriptive filenames.
- Remove secrets, API keys, and tokens before committing.



# here is how I did:
 
## News Summarizer — Multi-Provider API Integration (Lab 6.1)

Fetches news articles from NewsAPI, summarizes them with OpenAI, analyzes sentiment with Google Gemini (with automatic fallback between providers), enforces per-provider rate limits, supports concurrent async processing, and tracks token usage and API costs.

## Project Structure
- `config.py` — Loads environment variables, model settings, rate limits, and budget configuration.
- `news_api.py` — Fetches top headlines from NewsAPI with rate limiting.
- `llm_providers.py` — Integrates OpenAI and Google Gemini with rate limiters, token counting, fallback support, and cost tracking.
- `summarizer.py` — Orchestrates summarization, sentiment analysis, report generation, and `AsyncNewsSummarizer`.
- `main.py` — Interactive CLI runner for synchronous and concurrent processing.
- `test_summarizer.py` — Unit tests for cost tracking, token counting, NewsAPI, LLM providers, and summarizer logic.
- `.env.example` — Template for required API keys and runtime settings.
- `.gitignore` — Excludes `.env`, virtual environments, caches, and build artifacts.

## Setup
1. Create and activate a virtual environment and install dependencies from `requirements.txt`.
2. Copy `.env.example` to `.env` and add `NEWS_API_KEY`, `OPENAI_API_KEY`, and `GOOGLE_API_KEY`.
3. Validate configuration: `python config.py`.

## How to Run
- Run unit tests: `python -m pytest test_summarizer.py -v`
- Run interactive app: `python main.py`

## Example Output & Cost Notes
Processing 3 technology articles (6 LLM calls, 1,004 total tokens) cost approximately `$0.0003` using lightweight models (`gpt-4o-mini` and Gemini).