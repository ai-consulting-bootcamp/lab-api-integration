# Lab Proof — News Summarizer

This lab helped me understand how to integrate external APIs and multiple LLM providers into one Python application. I implemented news summarisation using OpenAI, sentiment analysis using Cohere, and fallback support between providers. I also explored synchronous and asynchronous processing, token counting and cost tracking. One challenge was correcting the asynchronous processing structure and updating the tests to match the Cohere integration. I solved these issues by restructuring the code and adapting the tests. All eight tests passed, and I successfully processed three news articles.

## Supporting Evidence

- [Test results](pytest_results.txt)
- [Application screenshot](main_app_screenshot.png)
