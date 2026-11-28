# News Summarizer — Multi-Provider Edition

## Overview

This project is a Python-based news summarizer that retrieves news articles from the News API, generates short summaries using OpenAI, and analyses sentiment using Cohere.

It supports both synchronous and asynchronous processing, allowing multiple articles to be processed concurrently.

## Features

- Fetches news articles by category.
- Generates article summaries using OpenAI.
- Uses Cohere for sentiment analysis.
- Includes a fallback to Cohere if OpenAI summarisation fails.
- Supports synchronous and asynchronous processing.
- Limits concurrent processing to three articles.
- Tracks token usage and estimated API costs.
- Includes unit tests using pytest.

## Requirements

- Python 3.10 or later
- OpenAI API key
- Cohere API key
- News API key

## Setup

1. Clone or download this repository.
2. Open the project folder in your terminal.
3. Install the dependencies:

   ```bash
   pip install -r requirements.txt
   ```

4. Create a `.env` file in the project root and add your API keys:

   ```text
   OPENAI_API_KEY=your_openai_api_key
   COHERE_API_KEY=your_cohere_api_key
   NEWS_API_KEY=your_news_api_key
   ENVIRONMENT=development
   DAILY_BUDGET=5.00
   ```

   Replace the placeholder values with your own API keys. Do not upload the `.env` file to GitHub.

## How to Run

Start the application:

```bash
python main.py
```

Follow the prompts to:

1. Select a news category: technology, business, health or general.
2. Choose how many articles to process (1–10).
3. Select synchronous or asynchronous processing.

The application fetches the articles, generates summaries, analyses sentiment and displays a report with token usage and estimated costs.

## Example Output

```text
NEWS SUMMARIZER - Multi-Provider Edition

Enter news category: technology
How many articles to process? (1-10): 3
Use async processing? (y/n): y

Fetching 3 articles from category: technology
Fetched 3 articles from News API

Processing 3 articles concurrently...

NEWS SUMMARY REPORT

1. Article title
   Source: News Source
   SUMMARY:
   Article summary

   SENTIMENT:
   Overall sentiment: Positive

COST SUMMARY
Total requests: 6
Total cost: $0.0002

Processing complete!
```

*Example based on a successful test run. Actual articles, token usage and costs will vary.*

## Testing

Run the unit tests using:

```bash
pytest test_summarizer.py
```

The tests cover cost tracking, token counting, News API integration, OpenAI integration and article summarisation.

## Cost Notes

The application tracks estimated costs based on token usage and the pricing values defined in `llm_providers.py`.

- OpenAI pricing is configured for the `gpt-4o-mini` model.
- Cohere's `command-a-03-2025` is recorded at zero cost, based on the trial-usage assumption in the project code and subject to Cohere's trial limits.
- A configurable budget threshold is set through `DAILY_BUDGET`.

These are application estimates, not a record of actual provider billing. Check the providers' dashboards for actual usage and charges.

## Project Structure

```text
news-summarizer/
│
├── config.py             # Configuration and API key validation
├── llm_providers.py      # OpenAI and Cohere integration and cost tracking
├── main.py               # Main application entry point
├── news_api.py           # News API integration
├── summarizer.py         # Article summarisation and async processing
├── test_summarizer.py    # Unit tests
├── requirements.txt      # Python dependencies
├── .gitignore            # Files excluded from Git
├── README.md             # Project documentation
└── lab_proof.md          # Lab reflection
```