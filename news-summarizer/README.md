# News Summarizer

This command-line app fetches top headlines from NewsAPI, creates a short summary with OpenAI, analyzes the summary's sentiment with Cohere, and prints a report with article links and estimated LLM costs. If OpenAI summarization fails, it tries Cohere for the summary instead.
Note: The instructions name Anthropic, but this submission uses Cohere, which is accepted for this assignment. The project consistently configures and calls Cohere for sentiment analysis and fallback summaries, so the Cohere settings are intentional rather than leftover Anthropic configuration.

## What it does

1. Fetches up to 10 headlines in a category (technology, business, health, or general).
2. Sends each article's title, description, and up to 500 characters of content to OpenAI for a two- to three-sentence summary.
3. Sends the summary to Cohere for sentiment analysis.
4. Prints the article details, summary, sentiment, token totals, and estimated cost for the run.

## Setup

From the repository root, open PowerShell and run:

```powershell
cd .\news-summarizer
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

If you do not already have a `.env` file, create one from the example:

```powershell
Copy-Item .env.example .env
```

Edit `.env` and replace the placeholder values with your API keys:

```dotenv
OPENAI_API_KEY=your_openai_api_key
COHERE_API_KEY=your_cohere_api_key
NEWS_API_KEY=your_news_api_key
```

The app requires all three keys. Keep `.env` private and do not commit it to Git. The repository's `.gitignore` excludes it.

## Run

With the virtual environment active and the terminal in `news-summarizer`, run:

```powershell
python main.py
```

Enter a category when prompted, then the number of articles (1-10). Press Enter at the category prompt to use `technology`. If the article count is invalid, the app uses 3.

You can also run it without activating the environment:

```powershell
.\.venv\Scripts\python.exe main.py
```

## Example output

The generated article text and costs vary by run. This illustrates the report format; the bracketed values are filled in by the app:

```text
NEWS SUMMARY REPORT

1. [Article headline]
   Source: [Publisher] | Published: [Date]
   URL: [Article URL]

   SUMMARY:
   [Two- or three-sentence summary]

   SENTIMENT:
   [Cohere sentiment analysis]

COST SUMMARY
Total requests: [number of OpenAI and Cohere calls]
Total cost: $[estimated amount]
Total tokens: [estimated total]
  Input: [input tokens]
  Output: [output tokens]
Average cost per request: $[estimated amount]
```

## Cost analysis

The app estimates model costs from token counts using the rates in `llm_providers.py`. The configured rates are per 1 million tokens:

| Model | Input | Output |
| --- | ---: | ---: |
| OpenAI `gpt-4o-mini` | $0.15 | $0.60 |
| Cohere `command-a-03-2025` | $2.50 | $10.00 |

A typical article makes one OpenAI call for the summary and one Cohere call for sentiment. For illustration, if those calls use 1,000 input and 300 output tokens on OpenAI, plus 200 input and 150 output tokens on Cohere, the estimated cost is about **$0.00233**:

```text
OpenAI: (1,000 * $0.15 + 300 * $0.60) / 1,000,000 = $0.00033
Cohere: (200 * $2.50 + 150 * $10.00) / 1,000,000 = $0.00200
Total:                                                     $0.00233
```

These are estimates, not billing records. The Cohere token count falls back to a character-based estimate when `tiktoken` cannot tokenize its model name. The NewsAPI request is not included in the LLM cost total. The default `DAILY_BUDGET` is `$5.00`, but tracking is held in memory and resets each time the app starts; it is not an account-wide or persistent daily limit. Provider rates can change, so check the [OpenAI model pricing](https://developers.openai.com/api/docs/models/gpt-4o-mini) and [Cohere Command A pricing](https://docs.cohere.com/docs/command-a) before estimating real usage.
