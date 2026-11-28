# LAB | API and Integration Patterns Lab 
delivered by _Carolina_, november 2026

# Scenario:

You're a developer at a news analytics company. Your team needs to process hundreds of news articles daily to provide summaries and sentiment analysis for clients. The system must be reliable (with fallback providers), efficient (processing multiple articles concurrently), and cost-effective (tracking API costs).

# The Project: The Daily Digest

## Multi-Provider News Summarizer

A Python application that fetches news articles from _NewsAPI_, summarizes them with OpenAI, analyzes sentiment with Anthropic, and tracks API usage and costs.

## Features

- Fetches top headlines by category
- Summarizes articles using OpenAI
- Performs sentiment analysis using Anthropic
- Falls back to another provider if a request fails
- Supports synchronous and concurrent processing
- Tracks token usage and estimated API cost
- Enforces a configurable daily budget
- Includes unit tests
- Optional FastAPI web interface

## Project Structure

news-summarizer/
├── config.py
├── news_api.py
├── llm_providers.py
├── summarizer.py
├── main.py
├── web_app.py
├── test_summarizer.py
├── requirements.txt
└── .env.example

## SetUp

Clone the repositoty and enter the project directory:

`cd news-summarizer
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt`

Create and activate a _Python virtual environment_ before installing the project dependencies. Use the activation command appropriate for your operating system.

Add your _API keys_ to _.env_ file, as _env.example_:

`OPENAI_API_KEY=your_openai_key
ANTHROPIC_API_KEY=your_anthropic_key
NEWS_API_KEY=your_newsapi_key

ENVIRONMENT=development
REQUEST_TIMEOUT=30
DAILY_BUDGET=5.00`

## Running the CLI Application

From inside the news-summarizer directory run in your terminal:

bash: `python main.py`

The application asks for:

1. News category
2. Number of articles, from 1 to 10
3. Whether to use concurrent processing

Example:

- Enter news category (technology/business/health/general): technology
- How many articles to process? (1-10): 2
- Use async processing? (y/n): y

# Example of an output:

Fetching 2 articles from category: technology
✓ Fetched 2 articles from News API

Processing 2 articles concurrently...

# News Summary Report

1. Example technology article
   Source: Example News
   Published: 2026-11-27T08:30:00Z

   SUMMARY:
   The article discusses recent developments in the technology sector
   and their potential impact on consumers.

   SENTIMENT:
   Overall sentiment: Positive
   Confidence: 80%
   Key emotional tone: Informative and optimistic

# Cost Summary

Total requests: 2
Total cost: $0.0018
Total tokens: 514
Average cost per request: $0.000882

**_The exact output varies because the application uses live news and LLM responses._**

## Running the Web Interface
The project also includes an optional web page built with *FastAPI*. With the virtual environment activated, run this from inside the news-summarizer directory:

bash: `uvicorn web_app:app --reload`

Then open http://127.0.0.1:8000 in your browser. Choose a category, choose how many articles to process (1 to 10) and, if you like, switch on *Async mode*, then click **Summarize**. Each article is shown as a card with its source, date, a link to the original story, the OpenAI summary and a colored sentiment badge from Anthropic. Click *Sentiment analysis* on a card to read the full analysis. The status bar shows the number of API calls and the total cost so far. Once *DAILY_BUDGET* is reached, the page shows a message and makes no more API calls. Interactive API docs are at http://127.0.0.1:8000/docs.

If you see *Address already in use*, another server is still running on port 8000. Stop it with Ctrl+C or start this one on another port with `--port 8001`. If you see *Could not import module "web_app"*, check that you are inside the news-summarizer directory.

## Running Tests

Bash: pytest test_summarizer.py -v

## Cost Analysis:

Each successfully processed article normally uses:

- One OpenAI request for summarization
- One Anthropic request for sentiment analysis

The application records:

- Input tokens
- Output tokens
- Number of requests
- Cost per request
- Total estimated cost
- Average cost per request
  The cost is calculated using the model prices configured in _llm_providers.py_
