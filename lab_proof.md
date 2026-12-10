# LAB | Two Brains, Zero Single Point of Failure

**Author:** Ha Son Phuong  
**Date:** December 10, 2026  
**Path:** Core path — Synchronous API integration with OpenAI and Cohere

## 1. Lab Goal

I built a synchronous news workflow that retrieves headlines from NewsAPI, summarizes available article information with OpenAI, and uses Cohere for sentiment analysis and summary fallback. The implementation tracks token usage and estimated production costs while keeping credentials in my private local environment.

## 2. Code and Supporting Files

- [Runtime configuration](config.py)
- [NewsAPI client](news_api.py)
- [OpenAI and Cohere providers](llm_providers.py)
- [Synchronous summarization workflow](summarizer.py)
- [Command-line application](main.py)
- [Automated tests](test_summarizer.py)
- [Dependencies](requirements.txt)
- [Safe environment template](.env.example)
- [Project setup and results](README.md)
- [Original lab instructions](instructions.md)
- [Grading rubric](rubric.md)
- [Cohere substitution notes](COHERE-CHANGES.md)

## 3. Input and Execution

I ran the application with category `technology` and article count `3`:

```bash
python main.py
```

I used ChatGPT for requirements interpretation, implementation planning, and review, and Codex for local implementation and automated verification. I configured credentials privately and performed the authenticated tests myself. No credential values are included in this report.

## 4. Execution Evidence

The following results are from my manual authenticated execution, not mocked tests.

| Check | Input | Result |
|---|---|---|
| NewsAPI | US, technology, 3 requested | 3 articles retrieved; titles, sources, dates, URLs, and descriptions returned. |
| OpenAI direct summary | Short public-park sample | Passed; 28 input and 14 output tokens, both provider-reported; estimated cost $0.0000126. |
| Cohere sentiment | Short public-park sample | Passed; positive, 95% model-reported confidence, optimistic and community-focused tone; 661 input and 36 output tokens; estimated cost $0.000585. |
| Cohere direct summary | Short bakery sample | Passed; 512 input and 16 output tokens; estimated cost $0.0001725. |
| Full application | `technology`, `3` | 3 retrieved, 3 processed, 0 failed; exit code 0. |
| Live execution screenshot | Full application run | [View the live execution evidence](evidence/live_execution.png). |
| Automated test screenshot | Day_1 test suite | [View the pytest results](evidence/pytest_results.png): 28 passed. |

The individual provider outputs were:

- **OpenAI summary:** “The city inaugurated a public park featuring walking paths and a community garden.”
- **Cohere sentiment:** positive, 95% model-reported confidence, with an optimistic and community-focused tone.
- **Cohere direct summary:** “The neighborhood bakery extended its hours in response to increased local demand.”

The full run made 6 LLM requests, using 2,672 input tokens and 227 output tokens. All counts were provider-reported; estimated input and output token counts were both zero. Total estimated production cost was **$0.00202845**: OpenAI **$0.00016845**, Cohere **$0.00186000**.

The complete automated test suite passed **28 tests** in the Day_1 environment. Tests use dummy configuration, mocked clients, and disabled dotenv loading. They verify transient fallback and both-provider failure through mocks; they do not simulate a real provider outage.

## 5. Final Output

| Article | Source | Summary provider | Sentiment provider | Sentiment | Confidence | Tone | Estimated cost |
|---|---|---|---|---|---:|---|---:|
| EXCLUSIVE: Injustice 3 Story Synopsis Reveals First Game Details | Insider Gaming | OpenAI | Cohere | positive | 85% | excited | $0.00065960 |
| Update to the Warhammer 40,000 rules site | Warhammer Community | OpenAI | Cohere | neutral | 85% | informative | $0.00067375 |
| The best games of 2026, picked by NPR's staff | NPR | OpenAI | Cohere | positive | 85% | enthusiastic | $0.00069510 |

The three article costs sum to the reported run total. Confidence values are model-reported, not calibrated probabilities. Separately, the successful Cohere direct-summary test verified that Cohere can perform the fallback summarization task. Automatic fallback itself was verified with mocked transient failures.

## 6. Failure and Limitations

The reported live run had no failed articles. NewsAPI may provide excerpts rather than full article text, so summaries can omit context and should be checked against original sources when factual fidelity matters. Sentiment is assessed from the generated summary, and confidence is model-reported rather than statistically calibrated.

Costs use production-price assumptions and can differ from actual account charges. Cohere token usage and billed units may differ. The cost tracker and rate-limit state are held in memory; the budget safeguard is per run and is not an externally enforced spending cap. NewsAPI and Cohere remain required dependencies. Fallback was not tested during a real provider outage. Async processing and advanced challenges were excluded because the rubric marks them optional.

## 7. Learning Reflection and Reusable Rule

**Personal reflection for my review:** [Add my own account of what challenged me, what I learned, how I addressed it, and one reusable rule for the next lab. This reflection is intentionally left for my input.]

## Completion Status

The mandatory synchronous application, documentation, live verification, and automated tests are complete. The personal reflection above remains for my review. No optional challenges were implemented.
