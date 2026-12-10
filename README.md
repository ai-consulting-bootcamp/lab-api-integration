# AI News Summarizer – Two Brains, Zero Single Point of Failure

Ironhack AI Consulting & Integration Bootcamp  
Week 2 – Day 4 | December 10, 2026

## Project Overview

A Python application that retrieves news articles, generates AI-powered summaries and analyzes sentiment using two different AI providers.

## Features

- News retrieval using NewsAPI
- Article summarization using OpenAI
- Sentiment analysis using Cohere
- Automatic fallback to Cohere if OpenAI fails
- Rate limiting and estimated cost tracking
- Configurable spending budget
- Interactive category and article count selection
- Automated testing

## Architecture

NewsAPI → OpenAI (summary) → Cohere (sentiment) → Final report

If OpenAI fails, Cohere takes over the summarization task.

## Setup

1. Clone the repository.
2. Create or activate a Python virtual environment.
3. Install the dependencies:

   `python -m pip install -r requirements.txt`

4. Copy `.env.example` to `.env`.
5. Add your OpenAI, Cohere and NewsAPI keys to `.env`.
6. Validate the configuration:

   `python config.py`

Never commit your real API keys to GitHub.

## How to Run

Run:

`python main.py`

Select a news category and the desired number of articles.

Available categories: general, business, technology, science, health, entertainment and sports.

## Automated Tests

Run:

`python -m pytest test_summarizer.py -v`

Result: **10 out of 10 tests passed**, including simulated provider failures and fallback behavior.

## Example Output

| Metric | Result |
|---|---:|
| Category | Technology |
| Articles processed | 5 |
| AI requests | 10 |
| Input tokens | 1,100 |
| Output tokens | 660 |
| Total tokens | 1,760 |
| Estimated total cost | $0.0054 |
| Average cost per request | $0.000539 |
| Neutral sentiment | 3 articles |
| Positive sentiment | 2 articles |

## Cost Analysis

The five-article test run produced an estimated cost of $0.0054, equivalent to approximately $0.00108 per article.

At the same average cost, processing 1,000 articles would cost approximately $1.08 in estimated AI usage.

Actual costs may vary depending on token usage, provider pricing and subscription plans. Cohere trial usage may be free.

## Project Structure

| File or folder | Purpose |
|---|---|
| `config.py` | Configuration and API key validation |
| `news_api.py` | News retrieval and rate limiting |
| `llm_providers.py` | AI providers, fallback and cost tracking |
| `summarizer.py` | Summarization, sentiment analysis and reporting |
| `test_summarizer.py` | Automated tests |
| `main.py` | Interactive application |
| `requirements.txt` | Python dependencies |
| `.env.example` | API key template |
| `.gitignore` | Excludes private and unnecessary files |
| `instructions.md` | Original lab instructions |
| `rubric.md` | Original assessment criteria |
| `evidence/` | Screenshots of successful execution |
| `lab_proof.md` | Lab evidence and learning reflection |
| `README.md` | Project documentation |

## Limitations and Future Improvements

- Summaries are based on available article excerpts rather than full articles.
- AI-generated information is not independently fact-checked.
- Sentiment confidence scores are model-generated estimates.
- Cost tracking is estimated and resets when the application restarts.
- NewsAPI may return fewer articles than requested.
- Future improvements could include caching, persistent cost tracking and asynchronous processing.

## Evidence

- [Automated tests](evidence/01-tests-passed.webp)
- [News summary report](evidence/02-news-summary.webp)
- [Lab proof and reflection](lab_proof.md)