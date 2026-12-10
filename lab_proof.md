# Lab Proof – Multi-Provider News Summarizer

## Learning Reflection

The goal of this lab was to build a multi-provider news summarizer using Python, NewsAPI, OpenAI and Cohere. I adapted `llm_providers.py` and `summarizer.py` to use Cohere instead of Anthropic. With AI-assisted tutoring, explanation and debugging, I learned about API integration, fallback mechanisms, exception handling, token counting, cost tracking, mocking and credential security. Running `pytest test_summarizer.py -v` produced the result `8 passed in 4.27s`. Both `summarizer.py` and `main.py` also passed syntax verification. The main challenge was an OpenAI 401 authentication error, while standalone Cohere and NewsAPI tests were successful. Full live integration testing remains pending. For future labs, I will test individual components before integrating them and improve the application by verifying provider fallback and implementing asynchronous processing.
