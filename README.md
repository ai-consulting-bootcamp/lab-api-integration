# Two brains, zero single point of failure

This project fetches NewsAPI headlines, summarizes each article with OpenAI, analyzes the resulting summary with Anthropic, and falls back to the other provider when the primary call fails. It includes rate limiting, token/cost tracking, a daily budget guard, synchronous processing, and bounded async processing.

## Setup

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

Add `OPENAI_API_KEY`, `ANTHROPIC_API_KEY`, and `NEWS_API_KEY` to `.env`. The code also reads the shared learning-environment `.env` for convenience, but that file is never copied or committed here.

## Run and verify

Each checkpoint is a Python module and prints a clear status message:

```bash
python config.py
python news_api.py
python -m pytest test_summarizer.py -v
python main.py
```

`main.py` asks for a category, article count, and whether to use async processing. Live runs require valid API keys and may incur small provider charges.

## File map

- `config.py`: environment loading and validation
- `news_api.py`: NewsAPI client and rate limiting
- `llm_providers.py`: OpenAI/Anthropic adapters, fallback, and cost tracker
- `summarizer.py`: sync/async orchestration and report output
- `test_summarizer.py`: mocked unit and integration-boundary tests
- `main.py`: interactive application
- `.env.example`, `requirements.txt`: setup templates
- `lab_proof.md`: short reflection and evidence notes

## Example output

```text
✓ Configuration validated for development environment
✓ Fetched 3 articles from News API
  ✓ Summary generated
  ✓ Sentiment analyzed
COST SUMMARY
Requests: 6
Total cost: $0.00xx
✓ Processing complete!
```

Costs depend on article length, model, and output size. The tracker estimates tokens locally, records input/output usage per request, warns at 90% of `DAILY_BUDGET`, and stops calls after the budget is exceeded.
