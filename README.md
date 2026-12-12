# Two brains, zero single point of failure

This repository contains everything you need for this lab.

## Files

- [`instructions.md`](./instructions.md) — the lab instructions
- [`rubric.md`](./rubric.md) — how your submission is graded; this is what the AI reviewer checks your PR against

## How to complete this lab

1. **Fork** this repository.
2. Do the work described in `instructions.md`, committing to your fork.
3. Open a **pull request** back into this repository.
4. You'll receive **AI feedback** on your PR based on `rubric.md`. Address any blocking feedback and push updates to the same PR.

## Submission hygiene

- Keep this repository scoped to this lab only — no unrelated projects or personal files.
- Use clear, descriptive filenames.
- Remove secrets, API keys, and tokens before committing.

## Project Overview

This project was developed as part of the Ironhack AI Consulting & Integration Bootcamp, Week 2.

The Multi-Provider News Summarizer is a Python application that retrieves news articles using NewsAPI, generates AI-powered summaries, and performs sentiment analysis using OpenAI and Cohere.

The application implements fallback logic to improve reliability when the primary LLM provider is unavailable.

## Key Features

- News retrieval through NewsAPI.
- AI-powered article summarization.
- Sentiment analysis using Cohere.
- Multi-provider integration with OpenAI and Cohere.
- Automatic provider fallback.
- Token counting and estimated API cost tracking.
- Budget monitoring.
- Error handling.
- Interactive command-line interface.
- Automated unit testing with pytest.

## Implementation Adaptations

- Cohere is used instead of Anthropic as the secondary LLM provider, following the alternative provider option provided in the Ironhack lab instructions.
- The application uses synchronous processing.
- Optional asynchronous processing was not implemented.

## Installation and Configuration

### Prerequisites

- Python 3.11
- pip
- Git
- OpenAI API key
- Cohere API key
- NewsAPI key

### Installation

Navigate to the application folder:

```bash
cd news-summarizer
```

Install the required dependencies:

```bash
pip install -r requirements.txt
```

### Environment Configuration

For a fresh installation, create a local `.env` file using the provided configuration template:

```bash
cp .env.example .env
```

Replace the placeholder values with your own API credentials.

The `.env` file is excluded from Git through `.gitignore` to protect sensitive credentials.

Never commit or share actual API keys.

## Running the Application

Run the main application:

```bash
python main.py
```

Select a news category:

- technology
- business
- health
- general

Enter the number of articles to process (1–10).

The application retrieves articles, generates summaries, performs sentiment analysis, and displays a report with estimated API usage costs.

## Project Structure

| File or Folder       | Purpose                                                         |
| -------------------- | --------------------------------------------------------------- |
| `news-summarizer/`   | Main application folder                                         |
| `config.py`          | Environment configuration and validation                        |
| `news_api.py`        | NewsAPI integration                                             |
| `llm_providers.py`   | OpenAI and Cohere integration, fallback logic and cost tracking |
| `summarizer.py`      | Article summarization, sentiment analysis and report generation |
| `test_summarizer.py` | Automated unit tests                                            |
| `main.py`            | Interactive application entry point                             |
| `requirements.txt`   | Python dependencies                                             |
| `.env.example`       | Environment configuration template                              |
| `.env`               | Private local API credentials, excluded from Git                |
| `.gitignore`         | Git exclusion rules                                             |
| `README.md`          | Project documentation                                           |
| `instructions.md`    | Original Ironhack lab instructions                              |
| `rubric.md`          | Original assessment criteria                                    |
| `lab_proof.md`       | Learning reflection and submission evidence                     |

## Unit Testing

Run the automated unit tests:

```bash
pytest test_summarizer.py -v
```

### Test Results

| Test                     | Result |
| ------------------------ | ------ |
| test_track_request       | PASSED |
| test_get_summary         | PASSED |
| test_budget_check        | PASSED |
| test_count_tokens        | PASSED |
| test_fetch_top_headlines | PASSED |
| test_fallback            | PASSED |
| test_ask_openai          | PASSED |
| test_initialization      | PASSED |
| test_summarize_article   | PASSED |

Actual terminal result:

```text
9 passed in 3.25s
```

All nine unit tests passed successfully without API credentials, using local calculations and mocked API responses.

Both summarizer.py and main.py also passed Python syntax verification.

## Example Output

The following results are from the successful live execution of the main application on 12 December 2026.

### Application Input

- News category: Technology
- Number of articles: 3
- Summarization provider: OpenAI
- Sentiment analysis provider: Cohere

### News Summary Report

| Article                                               | Source              | Sentiment | Reported confidence |
| ----------------------------------------------------- | ------------------- | --------- | ------------------- |
| Hollow Knight: Silksong – Sea of Sorrow DLC           | Nintendo Everything | Positive  | 95%                 |
| The minimalist phones are starting to figure it out   | The Verge           | Positive  | 85%                 |
| Google starts rolling out major Android Auto redesign | 9to5Google          | Positive  | 85%                 |

### Cost Summary

```text
Total requests: 6
Total cost: $0.0002
Total tokens: 1,070
   Input: 702
   Output: 368
Average cost per request: $0.000025

Processing complete!
```

The sentiment confidence percentages are model-generated estimates and have not been independently validated.

### Execution Evidence

- [Application execution](evidence/main_app_execution.png)
- [News summary report](evidence/main_app_report.png)
- [Cost summary](evidence/main_app_cost_summary.png)
- [Unit test results](evidence/pytest_results.png)
- [Successful fallback test](evidence/fallback_test.png)
- [Unit tests without API credentials](evidence/pytest_no_credentials.png)

## Cost Tracking and Budget Management

The application implements:

- Input and output token counting.
- Estimated API cost per request.
- Total accumulated API costs.
- Average cost per request.
- Configurable daily budget monitoring.

The configured daily budget is USD 5.00.

Cohere pricing is currently configured as a zero-cost placeholder for testing purposes. Actual provider pricing may differ.

### Actual Application Run – 12 December 2026

| Metric                             | Result     |
| ---------------------------------- | ---------- |
| News category                      | Technology |
| Articles processed                 | 3          |
| Total LLM requests                 | 6          |
| Total tokens                       | 1,070      |
| Input tokens                       | 702        |
| Output tokens                      | 368        |
| Total estimated cost               | $0.0002    |
| Average estimated cost per request | $0.000025  |

The application successfully processed three technology news articles using OpenAI for summarization and Cohere for sentiment analysis. The estimated processing cost remained below the configured daily budget of USD 5.00.

These figures represent application-generated estimates, not actual provider billing.

## Integration and Testing Results

- The initial OpenAI 401 authentication error was resolved after receiving a new API key and updating the environment configuration.
- OpenAI and Cohere API integration was successfully tested.
- NewsAPI retrieval was successfully tested.
- All eight automated unit tests passed in 2.95 seconds.
- Full end-to-end integration testing was successful.
- The main application successfully processed three technology news articles.
- Automatic fallback to Cohere was verified by simulating an OpenAI failure.

## Known Limitations

- Optional asynchronous processing was not implemented.
- Cohere pricing uses a zero-cost placeholder for testing purposes.
- Reported API costs are estimates rather than actual billing figures.
- The fallback test simulated a primary provider failure; not all possible failure scenarios were tested.

## Technologies Used

- Python 3.11
- OpenAI API
- Cohere API
- NewsAPI
- pytest
- tiktoken
- python-dotenv
- requests
- Git and GitHub
- Visual Studio Code
