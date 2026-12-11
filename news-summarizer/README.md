# News Summarizer

News Summarizer is a Python CLI that fetches top US headlines from NewsAPI and turns them into a report. It uses OpenAI's `gpt-4o-mini` to summarize each article and Cohere's `command-a-03-2025` to analyze the sentiment of the summary. If OpenAI summarization fails, it tries Cohere for the summary as well. The report includes article links, sources, publication times, and estimated LLM costs.

## Setup

From the project directory, use Python 3.11 or your existing `myenv` environment. To create a virtual environment in PowerShell, run:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

If you already have an active environment, run only the install command. Create or update `.env` in the project directory with your API keys:

```dotenv
NEWS_API_KEY=your_newsapi_key
OPENAI_API_KEY=your_openai_key
COHERE_API_KEY=your_cohere_key
```

All three keys are required at startup. Keep `.env` out of version control.

## Run

```powershell
python -X utf8 main.py
```

Choose a category (`technology`, `business`, `health`, or `general`) and an article count from 1 to 10. Enter `n` to process articles one at a time or `y` to process up to three articles concurrently. The UTF-8 option lets the CLI print its status symbols in PowerShell.

## Example output

This is an illustrative report excerpt for one technology article.

```text
NEWS SUMMARY REPORT

1. City library rolls out laptop lending program
   Source: Example News | Published: 2026-12-11T09:00:00Z
   URL: https://example.com/library-laptop-lending

   SUMMARY:
   The city library now lends laptops to cardholders for up to two weeks.
   The program starts at three branches and will expand based on demand.

   SENTIMENT:
   Positive with 85% confidence. The tone is optimistic and practical.

COST SUMMARY
Total requests: 2
Total cost: $0.0011
Total tokens: 690
  Input: 550
  Output: 140
Average cost per request: $0.000542
```

## Cost analysis

The following USD rates are the values configured in `llm_providers.py`.

| Model | Input per million tokens | Output per million tokens |
| --- | ---: | ---: |
| OpenAI `gpt-4o-mini` | $0.15 | $0.60 |
| Cohere `command-a-03-2025` | $2.50 | $10.00 |

The tracker multiplies input and output token counts by their respective rates and adds the two amounts. For the example above, a 400-input, 80-output token OpenAI summary costs $0.000108. A 150-input, 60-output token Cohere sentiment request costs $0.000975. That totals $0.001083 per article, or about $0.0108 for 10 articles with the same token counts and no fallback calls.

The report estimates LLM costs from prompt and response text. When a tokenizer is unavailable for a model, the app estimates one token per four characters. NewsAPI charges are outside the estimate.

`DAILY_BUDGET` defaults to $5.00 and can be set in `.env`. The tracker starts at zero each run and checks the accumulated estimate after each tracked request, so a request can push the total past the threshold.
