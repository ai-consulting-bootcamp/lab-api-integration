# Lab Proof – Two Brains, Zero Single Point of Failure

**Week 2 – Day 4 | December 10, 2026**

## 1. Lab Goal

Build a Python news summarizer that integrates multiple APIs, uses two AI providers, supports fallback mechanisms and tracks estimated costs.

## 2. Implementation

- [Configuration](config.py)
- [NewsAPI integration](news_api.py)
- [AI providers and fallback](llm_providers.py)
- [News summarizer](summarizer.py)
- [Automated tests](test_summarizer.py)
- [Main application](main.py)

## 3. Test Run and Evidence

Command: `python main.py`

- Effective category: technology
- Requested articles: 5
- Successfully processed articles: 5

### Automated Tests

All 10 tests passed, including simulated provider failures and fallback behavior.

![Automated tests](evidence/01-tests-passed.webp)

### Application Output

![News summary report](evidence/02-news-summary.webp)

## 4. Final Results

| Metric | Result |
|---|---:|
| Articles processed | 5 |
| Successful AI requests | 10 |
| Total estimated cost | $0.0054 |
| Total tokens | 1,760 |
| Automated tests passed | 10/10 |

## 5. Reflection and Limitations

Today's main challenges were managing multiple API keys, adapting the original Anthropic integration to Cohere and understanding how the different Python files work together. I solved these challenges by testing each component individually before connecting everything in the main application. I learned how fallback mechanisms, rate limiting and cost tracking can make AI applications more reliable. One limitation was that NewsAPI sometimes returned fewer articles than requested. Future improvements could include full article retrieval, fact-checking and persistent cost tracking.

## 6. Reusable Rule

Test each component independently before integrating it into a larger application. Never commit private API keys to GitHub.