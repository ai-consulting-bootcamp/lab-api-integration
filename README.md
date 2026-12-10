# News Summarizer

A command-line app that fetches top headlines from NewsAPI, summarizes each article with OpenAI, and asks Cohere to analyze the summary's sentiment. If OpenAI cannot produce a summary, the app tries Cohere as a fallback. It reports estimated token use and model costs at the end of each run.

## What it does

- Fetches up to 10 US top headlines in a selected category.
- Generates a short summary with OpenAI's `gpt-4o-mini` model.
- Analyzes sentiment with Cohere's `command-a-03-2025` model.
- Falls back to Cohere when OpenAI summary generation fails.
- Tracks estimated token use and cost for each LLM request.
- Offers synchronous or concurrent article processing. Concurrent mode processes up to three articles at a time.

## Requirements

- Python 3.10 or newer
- Conda (recommended for the supplied VS Code setup)
- API keys for [OpenAI](https://platform.openai.com/api-keys), [Cohere](https://dashboard.cohere.com/api-keys), and [NewsAPI](https://newsapi.org/register)

## Setup

Open this project folder in VS Code, then use the integrated terminal.

Activate the existing `myproject` Conda environment:

```bash
conda activate myproject
```

If you do not have that environment, create a project-local Conda environment and activate it:

```bash
conda create -n news-summarizer python=3.12 -y
conda activate news-summarizer
```

Install the Python dependencies into the active environment:

```bash
python -m pip install -r requirements.txt
```

In VS Code, select the same Conda environment as the Python interpreter for this workspace.

## Configuration

Copy the template to `.env`:

```bash
cp env.example .env
```

On Windows PowerShell, use:

```powershell
Copy-Item env.example .env
```

Edit `.env` and replace the three placeholder values with your own keys. Keep the file local; `.env` is ignored by Git.

```dotenv
OPENAI_API_KEY=your_openai_key
COHERE_API_KEY=your_cohere_key
NEWS_API_KEY=your_newsapi_key
ENVIRONMENT=development
MAX_RETRIES=3
REQUEST_TIMEOUT=30
DAILY_BUDGET=5.00
```

The app checks that all three keys are present when it starts. `REQUEST_TIMEOUT` is used for NewsAPI requests. `MAX_RETRIES` is present in the template but automatic retries are not implemented yet. `DAILY_BUDGET` sets the cost limit used by the in-memory tracker; when omitted, the code defaults to `$0.10` per process run. The supplied template sets it to `$5.00`.

## Run

From this directory, start the interactive app:

```bash
python main.py
```

Enter a category (`technology`, `business`, `health`, or `general`), the number of articles (1–10), and whether to use concurrent processing (`y` or `n`). An empty category selects `technology`; an invalid article count defaults to 3. Headlines are fetched for the US.

Example session:

```text
Enter news category (technology/business/health/general): technology
How many articles to process? (1-10): 3
Use async processing? (y/n): n
```

The app prints summaries and sentiment results, followed by a cost summary. In synchronous mode, an article-level failure is printed and the app continues with later articles.

## Example output

This is a shortened excerpt from the [captured application run](./evidence/main-run.txt):

```text
✓ Fetched 3 articles from News API

Processing 3 articles...
  → Summarizing with OpenAI...
  ✓ Summary generated
  → Analyzing sentiment with Cohere...
  ✓ Sentiment analyzed

✗ Failed to process article: 'NoneType' object is not subscriptable

NEWS SUMMARY REPORT
1. I Went To A 'Parents Should Know Before You Buy GTA 6' Talk This Weekend - Kotaku
   SUMMARY: The article discusses a recent talk aimed at parents...
   SENTIMENT: Neutral, 95% confidence

2. EXCLUSIVE: Injustice 3 Story Synopsis Reveals First Game Details - Insider Gaming
   SUMMARY: An exclusive report reveals that details about Injustice 3 have emerged...
   SENTIMENT: Positive, 85% confidence

COST SUMMARY
Total requests: 4
Total cost: $0.0023
Total tokens: 775
✓ Processing complete!
```

The captured run fetched three articles and returned two results. The third article had a missing field that the current processing code did not handle. News content and output vary from run to run.

## Cost analysis

The cost tracker estimates cost from the number of input and output tokens and the model rates defined in [`llm_providers.py`](./llm_providers.py):

| Provider | Model | Input rate per 1M tokens | Output rate per 1M tokens |
|---|---|---:|---:|
| OpenAI | `gpt-4o-mini` | $0.15 | $0.60 |
| OpenAI | `gpt-4o` | $2.50 | $10.00 |
| Cohere | `command-a-03-2025` | $2.50 | $10.00 |

In the captured run, two articles completed both LLM steps: four requests total, 775 estimated tokens, and an estimated cost of `$0.0023` (about `$0.00115` per completed article). The app's token counts and costs are estimates based on this local rate table; they may differ from provider billing, credits, and current rates. Cohere token counting uses a character-based fallback when the tokenizer does not recognize the Cohere model.

The budget tracker is in memory and resets each time the app starts, so `DAILY_BUDGET` currently acts as a per-run limit rather than a persistent daily account total. The tracker warns at 90% of the configured limit and raises an error when the total reaches or exceeds it.

## Tests

Run the unit tests from the active Conda environment:

```bash
python -m pytest -q
```

Captured evidence shows **8 tests passed**: [test output](./evidence/pytest.txt) and [test screenshot](./evidence/test-summarizer.png).

## Project files

| File | Purpose |
|---|---|
| `main.py` | Interactive command-line entry point |
| `config.py` | Loads and validates environment configuration |
| `news_api.py` | Fetches and normalizes NewsAPI headlines |
| `llm_providers.py` | Calls OpenAI and Cohere, applies rate limits, and estimates costs |
| `summarizer.py` | Processes articles and builds the report; includes concurrent mode |
| `test_summarizer.py` | Unit tests for the integration and summarizer |
| `env.example` | Safe configuration template; copy to `.env` |
| `evidence/` | Captured test and application output |

## Known limitation

Some NewsAPI articles can omit fields such as `content` or `description`. The current summarizer assumes those fields are present, so an affected article can fail. In concurrent mode, failed article tasks are currently omitted from the report without an individual error message. Normalizing missing values, logging concurrent failures, and adding a regression test are the next improvements.
