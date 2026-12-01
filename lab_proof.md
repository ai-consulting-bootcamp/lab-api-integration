# Lab Proof: API and Integration Patterns

## Supporting Files

- [main.py](main.py)
- [summarizer.py](summarizer.py)
- [llm_providers.py](llm_providers.py)
- [news_api.py](news_api.py)
- [config.py](config.py)
- [test_summarizer.py](test_summarizer.py)
- [README.md](README.md)
- [.env.example](.env.example)

## Sample Run (Input, Evidence, and Output)

- **Command / Input:** `python3 main.py --limit 3 --mode digest --provider cohere` (fetches top headlines via `NewsAPIClient` and summarizes them into a `digest` via `CohereProvider`).
- **Evidence Produced:** `Config.validate()` confirmed the `development` environment, `NewsAPIClient` retrieved live articles from NewsAPI, and `NewsSummarizer.create_digest()` filtered/formatted the articles and invoked `CohereProvider.generate()`.
- **Final Output:**

```text
✓ Configuration validated for development environment

=== News Summary (cohere) ===
**Financial News**  
- Chinese shares saw their biggest one-day rise in two years for the CSI 300 index, following Beijing's signals of increased support. (Financial Times)  

**Sports News**  
- NFL quarterback Aaron Rodgers was released by the Pittsburgh Steelers after publicly criticizing head coach Mike McCarthy, leaving questions about his future with other teams. (Yahoo Sports)
