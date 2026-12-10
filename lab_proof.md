## Start here

- [x] Only lab files are in this repo. No secrets are committed: `.env` is ignored and `.env.example` has placeholders.
- [x] `lab_proof.md` is the entry point.
- [x] First command: `.\.venv\Scripts\python.exe -m pytest test_summarizer.py -v` (mocked APIs, no keys needed). Result: 27 passed.
- [x] Then run the app: `.\.venv\Scripts\python.exe main.py` and enter `health`, `3`, and `y`. Result in section 2.

## What changed

- Built a news summarizer: NewsAPI fetches articles, OpenAI summarizes, Cohere scores sentiment.
- Added fallback between providers, rate limiting, and cost tracking.
- Wrote 27 offline tests. Added an async path that runs after the sync path.
- Bonus challenge 1: added an article cache (`cache.json`, keyed by URL) so a repeat run makes no API calls.

## Required deliverables map

| Required by the lab | Where |
| --- | --- |
| Source files | `config.py`, `news_api.py`, `llm_providers.py`, `summarizer.py`, `test_summarizer.py`, `main.py` |
| Configuration files | `requirements.txt`, `.gitignore`, `.env.example` |
| `README.md` (what it does, setup, run, example output, cost analysis) | [README.md](README.md) |
| One short reflective paragraph in `lab_proof.md` | the "Reflection" section below |
| `pytest` passing | [step9_checkpoint5.png](proof_images/step9_checkpoint5.png) |
| Main app processing 3 to 5 articles | [3 articles](proof_images/step10_checkpoint6_part1.png), [5 articles](proof_images/step8_part1.png) |
| Optional extras | async path (section 2), bonus article cache (section 2) |

There is no `lab_summary.md`. The lab instructions put the reflection paragraph in this file.

## 1. Lab goal and artifact changed

Goal: build a multi-provider news summarizer with fallback, rate limits, and cost tracking.

Files I wrote: `config.py`, `news_api.py`, `llm_providers.py`, `summarizer.py`, `main.py`, `test_summarizer.py`.

**Provider choice:** I used Cohere in place of Anthropic. The lab's note on LLM providers says OpenAI and Anthropic "are suggestions", that I can use another provider, and it names Cohere as a free alternative. `COHERE_API_KEY` replaces `ANTHROPIC_API_KEY`, and the Cohere client, model, rate limit, tests, and fallback logic follow the same design the lab describes for Anthropic.

## 2. One run and its evidence

- Command: `.\.venv\Scripts\python.exe main.py`
- Input: category `health`, article count `3`, async `y`.
- Evidence: [run and report](proof_images/step10_checkpoint6_part1.png) and [cost summary](proof_images/step10_checkpoint6_part2.png).

Other evidence:

| Check | File |
| --- | --- |
| Checkpoint 1: config validates | [step4_checkpoint1.png](proof_images/step4_checkpoint1.png) |
| Checkpoint 2: NewsAPI fetch | [step5_checkpoint2.png](proof_images/step5_checkpoint2.png) |
| Checkpoint 3: both providers and fallback | [step6_checkpoint3.png](proof_images/step6_checkpoint3.png) |
| Checkpoint 4: OpenAI summary, then Cohere sentiment | [step7_checkpoint4.png](proof_images/step7_checkpoint4.png) |
| Async run, 5 articles (`python summarizer.py --async`) | [step8_part1.png](proof_images/step8_part1.png), [step8_part2.png](proof_images/step8_part2.png) |
| Checkpoint 5: pytest, 24 passed (taken before the cache tests; 27 pass now) | [step9_checkpoint5.png](proof_images/step9_checkpoint5.png) |
| Bonus caching, first run: 4 requests, $0.0020 | [bonus_caching_part1.png](proof_images/bonus_caching_part1.png) |
| Bonus caching, second run: two cache hits, 0 requests, $0.0000 | [bonus_caching_part2.png](proof_images/bonus_caching_part2.png) |

## 3. Final output

```text
Processing 3 articles concurrently...
Trying OpenAI (primary)...
...
NEWS SUMMARY REPORT
(3 articles, each with an OpenAI summary and a Cohere sentiment such as "negative, 85% confidence")

COST SUMMARY
Total requests: 6
Estimated production cost: $0.0033
Input tokens: 753.0
Output tokens: 448.0
Average estimated cost per request: $0.000558
```

## 4. One failure or limitation

- Symptom: OpenAI raised `AuthenticationError` for every article in my first `main.py` run and in the `--async` run.
- Result: the fallback worked. Cohere wrote the summaries and the sentiment, so all articles were processed.
- Cause: `.vscode/settings.json` has `"python.terminal.useEnvFile": true`. VS Code loaded the placeholder `OPENAI_API_KEY` from `.env` into the terminal. It replaced my real Windows variable.
- Fix: I removed the `OPENAI_API_KEY` line from `.env` and opened a new terminal. `python llm_providers.py` then answered from OpenAI.
- The async screenshots ([part 1](proof_images/step8_part1.png), [part 2](proof_images/step8_part2.png)) were taken before the fix. They show the failure and prove the fallback.
- The final `main.py` run in section 2 was taken after the fix. OpenAI wrote the summaries and Cohere scored the sentiment.

## 5. One reusable rule

Never put placeholder values in `.env`. Tools can load it over my real environment variables. After editing `.env`, open a new terminal.

## Reflection

The main challenge was keeping the pipeline running when an API call failed. In the async run, OpenAI returned an authentication error, and the fallback to Cohere produced summaries and sentiment analyses for all five articles. After I fixed the cause, the final run used OpenAI for summaries and Cohere for sentiment. The 27 offline tests helped me verify fallback, concurrent processing, and the bonus cache independently of the live services. With the cache, my second run made 0 API requests. I learned to test provider failures alongside successful responses. Next, I would validate the category at the prompt so entering several categories together gives clear feedback.
