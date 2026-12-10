# Multi-provider news summarizer

The app fetches headlines from NewsAPI, asks OpenAI to summarize each article, and uses Cohere to analyze each summary's sentiment. If OpenAI fails to summarize an article, the app tries Cohere. The terminal report includes the headlines, summaries, sentiment, and estimated token costs. Results are cached by article URL, so the same article is never analyzed twice.

**Provider choice:** the lab instructions say OpenAI and Anthropic "are suggestions" and that you can use another provider, with Cohere named as a free alternative. This project uses Cohere in place of Anthropic. `COHERE_API_KEY` replaces `ANTHROPIC_API_KEY`.

## Setup

From the repository folder in PowerShell, create a virtual environment and install the dependencies. The lab was verified with Python 3.14.6. If the project already has a `.venv`, skip the first command.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

For a live run, configure the Windows user environment variables `OPENAI_API_KEY`, `COHERE_API_KEY`, and `NEWS_API_KEY`. Reopen VS Code or PowerShell after updating them so new processes inherit the settings. Keep credentials out of the repository. The tests supply synthetic settings and mock external calls.

## Run

```powershell
.\.venv\Scripts\python.exe main.py
```

1. Enter one category, such as `health`, `business`, `technology`, or `general`. Press Enter for `technology`.
2. Enter an article count from 1 to 10. Press Enter for 3.
3. Enter `y` to process up to three articles concurrently, or `n` to process them one at a time.

Run the unit tests with verbose output for Checkpoint 5.

```powershell
.\.venv\Scripts\python.exe -m pytest test_summarizer.py -v
```

## Example output

The recorded Checkpoint 6 run used `health`, `3`, and `y`. OpenAI wrote the summaries and Cohere analyzed their sentiment. No fallback was needed. [Run and article report](proof_images/step10_checkpoint6_part1.png) · [Cost summary](proof_images/step10_checkpoint6_part2.png)

```text
Fetching 3 articles from category: health
✓ Fetched 3 articles from News API

Processing 3 articles concurrently...
...
NEWS SUMMARY REPORT
...
COST SUMMARY
Total requests: 6
Estimated production cost: $0.0033
Input tokens: 753.0
Output tokens: 448.0
Average estimated cost per request: $0.000558

Processing complete!
```

## Test results and screenshots

- Unit tests: 27 pass. The [pytest screenshot](proof_images/step9_checkpoint5.png) shows the first 24, taken before the cache tests were added.
- Async run, 5 articles (`python summarizer.py --async`). OpenAI was failing in this run, so Cohere handled everything as the fallback: [part 1](proof_images/step8_part1.png) · [part 2](proof_images/step8_part2.png)
- Bonus caching, first run and second run: [part 1](proof_images/bonus_caching_part1.png) · [part 2](proof_images/bonus_caching_part2.png)
- All screenshots are listed in [`lab_proof.md`](lab_proof.md).

## Cost notes

- The recorded run estimated **$0.0033 for three articles**, or about **$0.0011 per article**. It recorded six requests: three OpenAI summaries and three Cohere sentiment analyses.
- The report estimates production costs in USD from OpenAI and Cohere token usage and the rates configured in [`llm_providers.py`](llm_providers.py). Actual charges depend on provider billing and usage.
- `DAILY_BUDGET` defaults to **$5.00**. The app checks accumulated estimated cost before each provider request. The total resets when the app restarts, and concurrent requests already in progress can exceed the threshold.
- Request fewer articles to reduce the number of LLM calls and the estimated cost.

## Bonus: article cache

- Each finished result is saved to `cache.json` in the project folder, keyed by the article's URL.
- On a cache hit, the app prints `✓ Cache hit` and makes no OpenAI or Cohere calls for that article. Title, source, and date still come from the freshly fetched headline.
- An article is cached only when both the summary and the sentiment succeeded, so a temporary failure is retried next time. Articles with no URL are never cached.
- `cache.json` is ignored by Git. Delete it to start with an empty cache.
- Recorded evidence (`technology`, `2`, `y`): the first run made 4 requests and cost an estimated $0.0020. The second run was two cache hits, 0 requests, and $0.0000. See the [first run](proof_images/bonus_caching_part1.png) and [second run](proof_images/bonus_caching_part2.png).
- Limitation: entries never expire, so a stale summary stays until you delete the file.

## File and folder map

| Path | Purpose |
| --- | --- |
| `README.md` | Setup, usage, sample output, costs, and repository layout |
| `main.py` | Interactive entry point for synchronous or concurrent processing |
| `summarizer.py` | Article summaries, sentiment analysis, batch processing, and report output |
| `news_api.py` | Fetches and normalizes headlines from NewsAPI |
| `llm_providers.py` | OpenAI and Cohere clients, provider fallback, rate limits, and cost tracking |
| `config.py` | Loads and validates runtime settings |
| `test_summarizer.py` | Offline tests for configuration, providers, cost tracking, and the summarizer |
| `requirements.txt` | Python dependencies for running the app and tests |
| `.env.example` | Configuration template with placeholder values |
| `.gitignore` | Excludes local credentials, virtual environments, caches, and logs |
| `cache.json` | Generated at run time, ignored by Git: cached summaries and sentiment by article URL |
| `.vscode/` | Workspace settings for VS Code |
| `proof_images/` | Screenshots of the lab checkpoints |
| `lab_proof.md` | Reviewer entry point for evidence and reflection |
| `instructions.md` | Lab instructions and checkpoints |
| `rubric.md` | Grading criteria |
