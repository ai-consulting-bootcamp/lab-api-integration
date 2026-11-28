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
- Rate-limit enforcement.s

## Part 4: News Summarizer Core Logic

### Objective
Connect the NewsAPI and LLM provider modules into an automated news summarization and sentiment analysis pipeline.

### Required Adaptations
- Replace Anthropic with Cohere.
- Maintain compatibility with the existing LLM provider module and budget controls.

### Workflow
1. Retrieve news articles from NewsAPI.
2. Prepare article text for summarization.
3. Generate a 2–3 sentence summary using OpenAI.
4. Pass the summary to Cohere for sentiment analysis.
5. Combine article information, summary and sentiment.
6. Generate a news report and cost summary.

### Software Engineering Practices
- Modularity: Reuse existing NewsAPI and LLM provider modules.
- Abstraction: Hide API-specific implementation details.
- Error handling: Manage provider and article processing failures.
- Incremental integration: Connect previously tested components.

### Limitations
- Articles are processed sequentially.
- Summaries are based on available NewsAPI content, not necessarily full articles.
- Sentiment confidence is estimated by the LLM, not independently validated.

### Test Status
- Integration test passed.
- Successfully retrieved and processed 2 news articles.
- Generated 2 OpenAI summaries and 2 Cohere sentiment analyses.
- Successfully generated news and cost reports.
- Total LLM requests: 4.
- Total tokens: 607.
- Estimated total cost: $0.0016.

### Issue Identified and Resolved
- NewsAPI returned missing article content (None), causing a processing error.
- Implemented defensive programming to handle missing content.
- Retesting confirmed successful processing of both articles.

### Testing Limitations
- Provider fallback and budget-exceeded scenarios were not independently tested.
- Summary accuracy and sentiment confidence were not independently validated.


## Part 5: Asynchronous Processing

### Objective
Improve processing efficiency by allowing multiple news articles to be processed concurrently.

### Business Requirements
- Reduce overall processing time.
- Support concurrent processing of multiple articles.
- Maintain cost tracking and rate-limit controls.

### Instructor's Implementation
- Inherit from the existing NewsSummarizer class.
- Use asyncio.to_thread() to reuse existing synchronous functions.
- Limit concurrent processing to three articles using a semaphore.
- Collect results using asyncio.gather().
- Test with five news articles.

### Additional Safeguards
- Thread locking for shared cost tracking.
- Thread locking for rate limiting.
- Explicit reporting of processing failures and budget errors.

### Software Engineering Practices
- Concurrency
- Inheritance
- Code reusability
- Thread safety
- Error handling

### Limitations
- Existing API clients remain synchronous.
- Budget enforcement is not a guaranteed spending ceiling.
- Cost tracking remains session-based.

### Known Technical Limitations

- **Budget enforcement:** Budget checks use accumulated costs. Actual request costs are only known after execution, so the configured budget is not a guaranteed spending ceiling.
- **Fallback logic:** Broad exception handling may trigger fallback for non-transient failures, including authentication and programming errors.
- **NewsAPI error handling:** Returning an empty list on API failure does not clearly distinguish between failed requests and successful requests containing no articles.
- **Configuration validation:** Validation during module import creates dependencies on environment variables, which can complicate isolated unit testing.

These limitations are acknowledged and deferred to future production improvements.c
### Test Status
Implementation and testing pending.

## Part 6: Unit Testing

### Objective
Verify that individual application components function correctly through automated testing.

### Business Requirements
- Ensure reliable cost calculations.
- Verify budget controls.
- Validate NewsAPI and LLM integration logic.
- Verify summarization and sentiment analysis.
- Reduce the risk of introducing bugs during future development.

### Required Adaptations
- Replace Anthropic with Cohere.
- Test API-reported token usage instead of the standalone token-counting function.
- Adapt mock API responses to match our implementation.

### Software Engineering Practices
- Automated unit testing using pytest.
- Mocking external API responses.
- Regression testing.
- Testing components independently.

### Limitations
- Mocked tests do not verify live API availability or AI output quality.
- Concurrent processing tests are deferred until Part 5 is implemented.

### Test Status
Implementation and testing pending.