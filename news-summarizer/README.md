# News Summarizer — Two Brains, Zero Single Point of Failure

A Python news summarization and sentiment analysis pipeline that retrieves top headlines from NewsAPI and routes LLM requests across two providers (OpenAI and Cohere) with fallback support, rate limiting, token counting, and cost tracking.

## What the Project Does

- Fetches news articles via `NewsAPI` (`news_api.py`).
- Summarizes articles and evaluates sentiment using a two-provider setup (`OpenAI` with `gpt-4o-mini` and `Cohere` with `command-a-03-2025` via `cohere.ClientV2`) in `llm_providers.py` and `summarizer.py`.
- Provides automatic fallback if a primary provider fails, enforces basic rate limiting, estimates token usage, checks a daily budget limit, and prints a cost summary via `main.py`.
- Includes unit tests (`test_summarizer.py`) using `pytest` and mocks so core logic can be verified quickly.

## File & Folder Map

- `config.py` — Loads environment variables, validates configuration, and defines model, rate-limit, and budget settings.
- `news_api.py` — Handles fetching and formatting news articles from NewsAPI.
- `llm_providers.py` — Implements `CostTracker`, token counting (`count_tokens`), rate limiting, and `LLMProviders` (`ask_openai`, `ask_cohere`, `ask_with_fallback`).
- `summarizer.py` — Implements `NewsSummarizer` (and `AsyncNewsSummarizer` for `main.py` import/async compatibility) to summarize articles and analyze sentiment.
- `test_summarizer.py` — Unit test suite (`pytest`) covering cost tracking, budget checks, token counting, NewsAPI parsing, LLM provider calls, and article summarization.
- `main.py` — Runs the end-to-end workflow on fetched articles and outputs summaries, sentiment analysis, and the final cost summary.
- `requirements.txt` — Lists required Python packages.
- `.env.example` — Template of required environment variables with placeholder values (no real API keys).
- `.gitignore` — Ignores secrets (`.env`, `.env.*` with `!.env.example` exception), caches (`__pycache__/`, `.pytest_cache/`), and build/log artifacts.
- `lab_proof.md` — Main submission entry point with run evidence, linked screenshots, limitations, and reflection.

## How to Set It Up

1. **Activate your Python environment and install dependencies:**
   ```bash
   conda activate newenv
   pip install -r requirements.txt
   ```

2. **Create your `.env` file from `.env.example`:**
   ```bash
   cp .env.example .env
   ```
   Add your actual `OPENAI_API_KEY`, `COHERE_API_KEY`, and NewsAPI key to `.env.` Never commit `.env` to Git.

3. **Verify model and environment settings:**
- Ensure Cohere uses `command-a-03-2025` (not a legacy Anthropic/Claude model ID).
- On Windows Conda environments where a broken `SSL_CERT_FILE` path causes TLS errors, unset `SSL_CERT_FILE` and point SSL/CA verification to `certifi` before running scripts.

## How to Run

1. **Run the unit test suite:**
    ```bash
    pytest -v
    ```
    You can also run `python test_summarizer.py`

2. **Run the full application:**
    ```bash
    python main.py
    ```
## Exmaple Output
Below is a representative end-to-end summary and cost block from running `python main.py`:
```
✓ Configuration validated for development environment
================================================================================
NEWS SUMMARIZER - Multi-Provider Edition
================================================================================

Enter news category (technology/business/health/general): technology
How many articles to process? (1-10): 3
Use async processing? (y/n): n

Fetching 3 articles from category: technology
✓ Fetched 3 articles from News API

Processing 3 articles...

Processing: EXCLUSIVE: Injustice 3 Story Synopsis Reveals First Game Det...
  → Summarizing with OpenAI...
  ✓ Summary generated
  → Analyzing sentiment with Cohere...
  ✓ Sentiment analyzed

Processing: Update to the Warhammer 40,000 rules site - Warhammer Commun...
  → Summarizing with OpenAI...
  ✓ Summary generated
  → Analyzing sentiment with Cohere...
  ✓ Sentiment analyzed

Processing: The best games of 2026, picked by NPR's staff - NPR...
  → Summarizing with OpenAI...
  ✓ Summary generated
  → Analyzing sentiment with Cohere...
  ✓ Sentiment analyzed

================================================================================
NEWS SUMMARY REPORT
================================================================================

1. EXCLUSIVE: Injustice 3 Story Synopsis Reveals First Game Details - Insider Gaming
   Source: Insider-gaming.com | Published: 2026-12-09T10:42:05Z
   URL: https://insider-gaming.com/exclusive-injustice-3-story-synopsis-reveals-first-game-details/

   SUMMARY:
   Insider Gaming has revealed the first story details and screenshots for the long-anticipated Injustice 3, suggesting a new direction for the sequel. Leaks indicate that the game may be officially announced at The Game Awards 2026.

   SENTIMENT:
   Overall sentiment: Positive (85% confidence).  
Key emotional tone: Excitement.  

The text conveys enthusiasm about new details and potential announcements for *Injustice 3*, highlighting anticipation and a positive outlook on the game's future direction.

   ----------------------------------------------------------------------------

2. Update to the Warhammer 40,000 rules site - Warhammer Community
   Source: Warhammer-community.com | Published: 2026-12-09T10:32:16Z
   URL: https://www.warhammer-community.com/articles/hinyh1uu/update-to-the-warhammer-40000-rules-site

   SUMMARY:
   The Warhammer Community has announced updates to the Munitorum Field Manual, which includes changes to the rules for Warhammer 40,000. These revisions aim to enhance gameplay and provide players with improved information and resources. For further details, fans are encouraged to visit the official Warhammer 40,000 rules site.

   SENTIMENT:
   Overall sentiment: Positive (85% confidence). The text conveys a positive tone by highlighting improvements and enhancements to the game, which suggests a beneficial update for the community. Key emotional tone: Optimistic and informative.

   ----------------------------------------------------------------------------

3. The best games of 2026, picked by NPR's staff - NPR
   Source: NPR | Published: 2026-12-09T10:00:00Z
   URL: https://www.npr.org/2026/12/09/nx-s1-6047514/best-games-2026-npr-gta-zelda

   SUMMARY:
   In 2026, NPR staff highlighted their favorite video games, with a notable emphasis on the groundbreaking release of Grand Theft Auto VI, which is poised to be one of the most profitable entertainment products ever. The article reflects on the diverse gaming landscape before and after this titanic release, showcasing the year's best offerings in the industry.

   SENTIMENT:
   Overall sentiment: Positive (85% confidence). The text expresses enthusiasm and admiration for the gaming industry, particularly highlighting the anticipated success of Grand Theft Auto VI. Key emotional tone: Excitement and appreciation.

   ----------------------------------------------------------------------------

================================================================================
COST SUMMARY
================================================================================
Total requests: 6
Total cost: $0.0002
Total tokens: 1,035
  Input: 676
  Output: 359
Average cost per request: $0.000026
================================================================================

✓ Processing complete!
```
## Cost Analysis
- **How costs are tracked:** `CostTracker` in `llm_providers.py` counts input and output tokens via `tiktoken` (falling back to `len(text) // 4` if needed), computes per-request cost from `PRICING` (per 1,000,000 tokens), accumulates total_cost, warns near budget limits, and raises an exception if `DAILY_BUDGET` is exceeded.
- **Observed run metrics:** In the recorded `main.py` run, the pipeline made 6 requests totaling 1,035 tokens (676 input and 359 output), resulting in a total estimated cost of $0.0002 ($0.000026 average per request).
- **Pricing & rate-limit notes:** In the current setup, `gpt-4o-mini` is priced at `$0.15` / 1M input tokens and `$0.60` / 1M output tokens, while `command-a-03-2025` is set to `$0.00` in `PRICING`. Actual costs and throughput depend on your provider account tier, RPM rate limits, and number of processed articles.

## Troubleshooting Notes
- **Windows Conda `SSL_CERT_FILE` conflict:** Unsetting invalid `SSL_CERT_FILE` values and using `certifi` resolved certificate verification issues
- **Leftover Claude/Anthropic references:** Updating `config.py` to `command-a-03-2025` fixed a `404` model error, and switching `ask_anthropic` to `ask_cohere` in `summarizer.py` fixed `test_summarize_article`.
- **Optional async import in `main.py`:** Adding `AsyncNewsSummarizer` to `summarizer.py` resolved the `ImportError` when running `main.py` after skipping optional Step 8.
- **`.gitignore` wildcard behavior:** Adding `!.env.example` after `.env.*` ensures `.env.example` stays tracked while `.env` remains ignored.