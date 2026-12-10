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

- Cohere replaces Anthropic as the secondary LLM provider.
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
| test_ask_openai          | PASSED |
| test_initialization      | PASSED |
| test_summarize_article   | PASSED |

Actual terminal result:

```text
8 passed in 4.27s
```

All eight unit tests passed successfully using local calculations and mocked API responses.

Both summarizer.py and main.py also passed Python syntax verification.

## Example Output

The following is an illustrative example of the expected application output, not a verified live execution result.

```text
NEWS SUMMARY REPORT

1. Example News Article
   Source: Example News Source

   SUMMARY:
   AI-generated article summary.

   SENTIMENT:
   Positive sentiment.

COST SUMMARY
Total requests: 2
Total cost: Estimated API usage cost
```

## Cost Tracking and Budget Management

The application implements:

- Input and output token counting.
- Estimated API cost per request.
- Total accumulated API costs.
- Average cost per request.
- Configurable daily budget monitoring.

The configured daily budget is USD 5.00.

Cohere pricing is currently configured as a zero-cost placeholder for testing purposes. Actual provider pricing may differ.

## Known Limitations

- Live OpenAI requests returned a 401 authentication error.
- The standalone Cohere API test was successful.
- NewsAPI retrieval was successfully tested.
- All eight automated unit tests passed.
- Full end-to-end live integration testing remains pending.
- Optional asynchronous processing was not implemented.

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
