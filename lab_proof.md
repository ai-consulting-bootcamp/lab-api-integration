# Lab proof — Multi-Provider News Summarizer (Lab M2.03)

## Reflection

The main challenge was building a two-provider pipeline without an Anthropic key, so I used Cohere's free trial (allowed by the lab) as the second brain and adapted `llm_providers.py`, `config.py` and the tests to its SDK (`cohere.ClientV2`, `response.message.content[0].text`, `usage.billed_units`). A second snag was `pytest` failing with `No module named 'cohere'`, because the bare `pytest` command used the Mac's system Python; `python -m pytest` fixed it by running inside `.venv`. I learned how chaining (OpenAI summary → Cohere sentiment), fallback, per-provider rate limiting and token-based cost tracking fit together, and how mocks let me test all of it without spending money. Next I would return sentiment as structured JSON, add caching for repeated articles, and add retries with exponential backoff before falling back.

## CFU evidence

**1. Lab goal and artifacts changed.** Build a news summarizer that uses two LLM providers with chaining, fallback, rate limiting, cost tracking, tests and env-based config. I created `config.py`, `news_api.py`, `llm_providers.py`, `summarizer.py`, `test_summarizer.py`, `main.py`, `requirements.txt`, `.env.example`, `.gitignore` and [`README.md`](./README.md). Anthropic was replaced by Cohere (`command-r-08-2024`).

**2. One input/run and its evidence.**
- Input: `python main.py` → category `technology`, `4` articles, async `n`.
- Evidence: [`proof/main_run_output.txt`](./proof/main_run_output.txt). Each article shows `✓ Summary generated` (OpenAI) then `✓ Sentiment analyzed` (Cohere).
- Async run (`technology`, `5`, `y`): [`proof/main_async_run_output.txt`](./proof/main_async_run_output.txt). 3 articles start at once (Semaphore = 3), then 4 and 5 start as slots free up.
- Tests: `python -m pytest test_summarizer.py -v` → **11 passed** ([`proof/pytest_output.txt`](./proof/pytest_output.txt)).
- Provider check (`python llm_providers.py`): OpenAI and Cohere both answered, fallback test used OpenAI, total cost $0.0001 for 3 requests.

**3. Final output.** A news report with title, source, URL, a 2–3 sentence summary and a sentiment verdict per article, then a cost summary. The sync run of 4 articles took 8 requests, 1,384 tokens and cost **$0.0004**. The async run of 5 articles took 10 requests, 1,682 tokens and cost **$0.0005**.

**4. One failure / limitation.**
- The fallback never triggered in live runs, because OpenAI never failed; it is proven only by the mocked test `test_fallback_to_cohere`.
- The Cohere trial key is limited to about 20 calls/min. `COHERE_RPM = 20` throttles calls to one every 3 s, so large async batches are capped by that limit rather than by concurrency.
- Sentiment comes back as free text, not a structured field.

**5. Reusable rule for the next lab.** Always run tools through the project's interpreter (`python -m pytest`, `python -m pip`) so the virtual environment is used, and test each boundary (config, data API, LLM, orchestration) on its own before wiring them together.
