# Lab Summary — Multi-Provider News Summarizer

This lab helped me understand how multiple LLM providers can be integrated into a reliable AI workflow, where the output of one model becomes the input of another. I used NewsAPI for article retrieval, OpenAI for summarization and Cohere for sentiment analysis, implementing bidirectional fallback, exponential backoff, rate limiting, cost tracking and controlled concurrent processing. One important learning was the distinction between temporary API failures, permanent provider errors and programming errors, as well as the importance of SDK-compatible test fixtures. Following reviewer feedback, I expanded the automated test suite from 36 to 44 successfully passing tests. Across four article-processing runs, the application successfully processed 13 article instances through 26 LLM requests at an estimated production cost of $0.012793. In a daily production workflow, the first failure mode I would monitor is API quota exhaustion or HTTP 429 errors, alongside retry frequency, fallback activation, failed articles and accumulated costs.

## Supporting Documentation

- [README — Project documentation](README.md)
- [Lab Proof — Implementation and execution evidence](lab_proof.md)
- [Regression testing evidence](screenshots/14_regression_tests_after_review.png)
- [Live execution evidence](screenshots/15_live_execution_after_review.png)
