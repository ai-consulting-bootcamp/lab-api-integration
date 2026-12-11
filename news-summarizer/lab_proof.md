# Lab Proof for the News Summarizer

## Entry Point & Linked Artifacts

- CLI entry point [main.py](./main.py)
- Article processing [summarizer.py](./summarizer.py)
- OpenAI and Cohere integration [llm_providers.py](./llm_providers.py)
- Setup, illustrative output, and cost analysis [README.md](./README.md)

## Run & Query Details

### Input

- Provider smoke test prompt `What is Python? Answer in one sentence.`
- Async verification inputs `[2, 0, 1]` with a stub that divides 10 by each input to simulate one failed article.

### Evidence Produced

- The provider smoke test printed an OpenAI response and exposed a Cohere HTTP 400 error with the message `model parameter is required`.
- After the fixes, the import check in `myenv` loaded `main.py` successfully and the async verification passed.

### Final Output

- The async verification returned `[5, 10]`, preserving the order of successful results. The README shows an illustrative news report and cost breakdown.

## Failure or Limitation Hit

Cohere rejected the request because the chat call still contained placeholders, and the CLI stopped at startup because the async class was missing. I passed the configured model and prompt to Cohere and added `AsyncNewsSummarizer` to run the existing summarizer in worker threads. I learned to trace an API error back to the arguments my code sent. The async check used a stub, so live results after the fixes remain unverified. Next, I would log individual article failures and use provider-reported token counts for cost estimates.
