# News Summarizer

News Summarizer is a Python command-line application that fetches top headlines from NewsAPI, summarizes each article with OpenAI, analyzes sentiment with Cohere, and reports token usage and estimated cost. It supports synchronous and concurrent asynchronous processing, provider fallback, rate limiting, and a daily budget check.

## Project files

- `config.py` — environment variables and application settings.
- `news_api.py` — NewsAPI client and article normalization.
- `llm_providers.py` — OpenAI/Cohere clients, fallback logic, token counting, and cost tracking.
- `summarizer.py` — article summarization, sentiment analysis, and report generation.
- `main.py` — interactive command-line entry point.
- `test_summarizer.py` — unit tests using mocks; no real API calls are made.
- `lab_proof.md` — reviewer entry point and execution evidence.

## Setup

```bash
git clone <your-repository-url>
cd news_summarizer
python -m venv .venv
source .venv/bin/activate       # Windows: .venv\\Scripts\\activate
pip install -r requirements.txt
cp .env.example .env
```

Edit `.env` and provide `OPENAI_API_KEY`, `CO_API_KEY`, and `NEWS_API_KEY`. Do not commit `.env` or real API keys.

## Run

Run the tests:

```bash
pytest -q
```

Run the application:

```bash
python main.py
```

Choose a category, request 1–10 articles, and choose synchronous or asynchronous processing. The application prints each article's title, source, URL, summary, sentiment, and a cost summary.

## Example output

```text
NEWS SUMMARY REPORT
1. Example technology headline
   SUMMARY: The article explains a new technology release and its expected impact.
   SENTIMENT: Neutral (80% confidence)

COST SUMMARY
Total requests: 10
Total cost: $0.0054
✓ Processing complete!
```

## Cost analysis

The default configuration uses `gpt-4o-mini` for summaries and Cohere `command-a-03-2025` for sentiment analysis. The program estimates cost from counted input and output tokens and prints the total after each run. A five-article run normally makes ten LLM requests—one summary and one sentiment request per article. Actual cost varies with article length and response length; the configured default daily budget is `$5.00`.

## Testing and evidence

The test suite mocks NewsAPI, OpenAI, and Cohere, so it does not spend money or require live API keys. See [`lab_proof.md`](lab_proof.md) for the test command, application input, screenshots, and a documented limitation.
