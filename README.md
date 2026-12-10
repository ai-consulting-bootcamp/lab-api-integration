# Two Brains, Zero Single Point of Failure
## Multi-Provider News Summarizer

### 1. Project overview

This project is a Python-based news summarization application that retrieves news headlines using NewsAPI and processes articles using two independent large language model providers: OpenAI and Cohere.

The application uses OpenAI as its primary summarization provider. If OpenAI summarization fails, Cohere automatically takes over as the fallback provider. Cohere also performs sentiment analysis on the generated summaries.

The application includes API error handling, request pacing, token usage tracking, estimated API costs, and a persistent daily spending budget.

### 2. Technology stack

- Python 3
- NewsAPI – news article retrieval
- OpenAI API – primary summarization
- Cohere API – fallback summarization and sentiment analysis
- Requests – HTTP communication
- python-dotenv – environment configuration
- tiktoken – token counting
- pytest – automated testing

### 3. Project setup

**Requirements:** Python 3 and API credentials for NewsAPI, OpenAI, and Cohere.

Clone the repository and navigate to the project folder.

Create and activate a virtual environment:

```bash
py -m venv .venv
source .venv/Scripts/activate
```

Install dependencies:

```bash
python -m pip install -r requirements.txt
```

#### API configuration

The application currently loads credentials from a central `API.env` file on the development machine.

The configuration expects these environment variables:

```text
OPENAI_API_KEY
COHERE_API_KEY
NEWS_API_KEY
OPENAI_MODEL
COHERE_MODEL
DAILY_BUDGET_USD
```

The example configuration is provided in `.env.example`.

For another computer, update the credential-file path in `config.py` or adapt the configuration to load a local `.env` file. Never commit actual API keys or credentials.

### 4. Running the application

Start the application from the project directory:

```bash
python main.py
```

The application asks for a country code and the number of articles to process (between 1 and 5).

It then retrieves headlines, generates summaries, analyzes sentiment, and displays a usage and cost report.

**Important:** Running the application makes external API requests. OpenAI and Cohere usage may incur charges.

### 5. Example output

The following is illustrative output showing the expected format, not a record of a live API run.

```text
======================================================================
TWO BRAINS, ZERO SINGLE POINT OF FAILURE
MULTI-PROVIDER NEWS SUMMARIZER
======================================================================

Loading application configuration...
Configuration loaded successfully.

Fetching up to 3 headlines...
Successfully retrieved 3 articles.

Processing: Example news headline...
  Summarizing with OpenAI...
  Summary generated successfully.
  Analyzing sentiment with Cohere...
  Sentiment analyzed successfully.

======================================================================
NEWS SUMMARY REPORT
======================================================================

1. Example news headline
   Source: Example News
   Summary provider: openai

   SUMMARY:
   A concise two-to-three-sentence summary of the article.

   SENTIMENT:
   Overall sentiment: Neutral
   Confidence: 85%
   Key emotional tone: Informative

======================================================================
COST SUMMARY
======================================================================
Total requests: 6
Total estimated cost: Calculated from tracked usage
Total tokens: Calculated from tracked usage
======================================================================
```

### 6. Provider fallback and error handling

The application follows this workflow:

1. Retrieve news articles from NewsAPI.
2. Send each article to OpenAI for summarization.
3. If OpenAI fails, use Cohere to generate the summary.
4. Send the resulting summary to Cohere for sentiment analysis.
5. If sentiment analysis fails, return `Unable to analyze sentiment`.
6. Continue processing other articles if an individual article fails.

This design reduces dependency on a single LLM provider.

### 7. Cost tracking and budget control

The application tracks input and output tokens for both providers and calculates estimated costs using configured model pricing.

The cost tracker:
- Records provider, model, token usage, and estimated cost.
- Accumulates daily spending.
- Persists usage records in `.usage.json`.
- Restores the current day's usage when the application starts again.
- Checks the daily spending budget before and after API requests.
- Displays a warning when 90% of the budget has been used.

The configured daily budget is USD 1.00.

Pricing is based on static values in `llm_providers.py` and should be reviewed against the providers' current pricing before use. Token counts and resulting costs may be estimates where provider usage data is unavailable.

The usage history is local to the machine and is excluded from Git.

### 8. Testing

The project uses pytest and mocked API responses to test application behavior without requiring live API requests.

Run the complete test suite:

```bash
python -m pytest -v
```

The current test suite contains 21 tests covering:

- NewsAPI success and error handling.
- OpenAI and Cohere cost tracking.
- Daily budget enforcement.
- Persistent usage tracking.
- Token counting.
- Primary-provider and fallback summarization.
- Sentiment analysis failure handling.
- Article processing and main application behavior.

**Verified result:** 21 tests passed.

### 9. Project structure

```text
lab-api-integration/
│
├── config.py
├── news_api.py
├── llm_providers.py
├── summarizer.py
├── main.py
│
├── test_news_api.py
├── test_providers.py
├── test_summarizer.py
├── test_main.py
│
├── requirements.txt
├── .gitignore
├── .env.example
├── README.md
└── lab_proof.md
```

| File | Purpose |
|---|---|
| `config.py` | Loads and validates application settings and credentials. |
| `news_api.py` | Retrieves news articles and handles NewsAPI errors. |
| `llm_providers.py` | Manages OpenAI and Cohere, request pacing, token usage and costs. |
| `summarizer.py` | Summarizes articles, applies fallback logic and analyzes sentiment. |
| `main.py` | Runs the interactive application. |
| `test_news_api.py` | Tests NewsAPI behavior using mocks. |
| `test_providers.py` | Tests provider usage, costs and budget tracking. |
| `test_summarizer.py` | Tests summarization, fallback and sentiment behavior. |
| `test_main.py` | Tests the main application workflow. |
| `.env.example` | Provides an example configuration template without real credentials. |
| `.gitignore` | Excludes credentials, virtual environments, caches and local usage history. |
| `lab_proof.md` | Contains the project reflection and submission evidence. |

### 10. Current limitations and future improvements

- Cost estimates depend on configured pricing and available token usage information.
- Daily usage history is stored locally rather than in a shared database.
- Request pacing is implemented locally and does not guarantee compliance with every provider account's rate limits.
- Live end-to-end API behavior should be verified separately from the mocked automated tests.

Potential future improvements include response caching, persistent database storage, additional providers, and a web interface.
