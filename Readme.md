# News Summarizer

## Project Overview

An automated news summarizer that retrieves news articles, generates AI summaries and performs sentiment analysis using multiple LLM providers.

## Part 1: Configuration

- Configured OpenAI, Cohere and NewsAPI.
- Replaced Anthropic with Cohere.
- Stored API keys securely in `.env` and excluded them from Git.
- Centralized application settings in `config.py`.

## Part 2: NewsAPI Integration

- Created a reusable API wrapper.
- Implemented rate limiting and request error handling.
- Standardized retrieved article data.
- Successfully retrieved three technology news articles.

### Limitations

- Failed requests are not automatically retried.
- Rate limiting and error handling have not been independently tested.

## Part 3: LLM Provider Integration

### Design Decisions

- Replaced Anthropic with Cohere's V2 API.
- Used API-reported token usage instead of estimating tokens with `tiktoken`.
- Included production pricing for cost estimation.
- Prevented fallback logic from bypassing budget checks.
- Set a conservative Cohere rate limit of 10 requests per minute.

### Limitations

- Cohere trial costs represent estimated production costs rather than actual charges.
- The budget tracker resets when the application restarts.
- The application cannot guarantee a strict daily spending cap.
- Cohere model access and actual account rate limits remain unverified.

### Test Results – Checkpoint 3

- Successfully tested OpenAI and Cohere API integrations.
- Successfully executed the fallback function with OpenAI as the primary provider.
- Recorded token usage and estimated production costs across both providers.
- Total API requests: 3
- Total input tokens: 42
- Total output tokens: 110
- Total estimated cost: $0.00042245
- Average estimated cost per request: $0.00014082

### Remaining Testing

- Simulated provider failure to verify fallback activation.
- Budget enforcement.
- Rate-limit enforcement.