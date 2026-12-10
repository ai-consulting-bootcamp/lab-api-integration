# AI News Summarizer

## Project Overview

This project is an AI-powered news summarizer that collects
news articles using NewsAPI.

It uses OpenAI to generate summaries and Cohere to analyze
the sentiment of those summaries.

Cohere also acts as a backup provider if OpenAI fails.

## Features

- News article retrieval
- AI-generated summaries
- Sentiment analysis
- Multi-provider fallback
- Estimated API cost tracking
- Rate limiting
- Asynchronous article processing
- Unit testing

## Technologies Used

- Python
- OpenAI API
- Cohere API
- NewsAPI
- Pytest
- Python-dotenv
- Requests
- Asyncio
- Tiktoken

## Setup Instructions

1. Install Python 3.10 or higher.
2. Create a virtual environment:

```powershell
python -m venv .venv
```

3. Activate the virtual environment:

```powershell
.\.venv\Scripts\Activate.ps1
```

4. Install the required libraries:

```powershell
python -m pip install -r requirements.txt
```

5. Copy .env.example to .env.
6. Add your own OpenAI, Cohere and NewsAPI keys.

Never upload your actual API keys to GitHub.

## How to Run

Run the following command:

```powershell
python main.py
```

Choose a news category, the number of articles and
whether to use asynchronous processing.

## Project Structure

| File | Purpose |
|---|---|
| config.py | Loads and validates settings |
| news_api.py | Collects news articles |
| llm_providers.py | Connects to OpenAI and Cohere |
| summarizer.py | Generates summaries and sentiment |
| test_summarizer.py | Tests the application |
| main.py | Starts the application |
| requirements.txt | Lists required libraries |
| .env.example | Provides an API configuration template |
| .gitignore | Protects private and unnecessary files |
| evidence/ | Contains screenshots of application results |
| lab_proof.md | Contains assignment evidence and reflection |

## Testing

Run:

```powershell
python -m pytest test_summarizer.py -v
```

Test results: [3 tests passed]

## Example Output

News category: [Insert actual category]

Number of articles: [Insert actual number]

Summary: [Insert one actual summary]

Sentiment: [Insert actual sentiment result]

## Cost Analysis

The application estimates API costs based on input and
output tokens.

Total requests: [Insert actual number]

Total estimated cost: [Insert actual cost]

The estimated costs are based on the pricing figures
provided in the lab instructions.

## Limitations

- NewsAPI may provide incomplete article content.
- AI summaries and sentiment analysis can contain errors.
- Token counts and costs are estimates.
- API providers may become unavailable or reach their limits.
- Budget tracking applies to the current application run.

## Evidence

- [Test results](evidence/pytest_results.png)
- [Application results](evidence/main_app_results.png)
- [Lab proof](lab_proof.md)
