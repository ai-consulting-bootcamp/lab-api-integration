"""News summarizer: OpenAI summarizes, Cohere analyzes sentiment."""
from news_api import NewsAPI
from llm_providers import LLMProviders


class NewsSummarizer:
    """Summarize news articles using two LLM providers."""

    def __init__(self):
        self.news_api = NewsAPI()
        self.llm_providers = LLMProviders()

    def summarize_article(self, article):
        """Summarize one article and analyze its sentiment."""
        print(f"\nProcessing: {article['title'][:60]}...")

        # Build the text we send to the LLM (limit content length to save tokens)
        article_text = (
            f"Title: {article['title']}\n"
            f"Description: {article['description']}\n"
            f"Content: {article['content'][:500]}"
        )

        # Step 1: summary with OpenAI (fast and cheap); falls back to Cohere
        summary_prompt = f"Summarize this news article in 2-3 sentences:\n\n{article_text}"
        summary_result = self.llm_providers.ask_with_fallback(summary_prompt, primary="openai")
        summary = summary_result["response"]
        print(f"  ✓ Summary by {summary_result['provider']}")

        # Step 2: pass the SUMMARY to Cohere for sentiment; falls back to OpenAI
        sentiment_prompt = (
            f'Analyze the sentiment of this text: "{summary}"\n\n'
            "Provide:\n"
            "- Overall sentiment (positive/negative/neutral)\n"
            "- Confidence (0-100%)\n"
            "- Key emotional tone\n\n"
            "Be concise (2-3 sentences)."
        )
        try:
            sentiment_result = self.llm_providers.ask_with_fallback(sentiment_prompt, primary="cohere")
            sentiment = sentiment_result["response"]
            sentiment_provider = sentiment_result["provider"]
            print(f"  ✓ Sentiment by {sentiment_provider}")
        except Exception as e:
            print(f"  ✗ Sentiment failed on both providers: {e}")
            sentiment = "Unable to analyze sentiment"
            sentiment_provider = "none"

        return {
            "title": article["title"],
            "source": article["source"],
            "url": article["url"],
            "published_at": article["published_at"],
            "summary": summary,
            "summary_provider": summary_result["provider"],
            "sentiment": sentiment,
            "sentiment_provider": sentiment_provider,
        }

    def process_articles(self, articles):
        """Process a list of articles one by one; skip any that fail."""
        results = []
        for article in articles:
            try:
                results.append(self.summarize_article(article))
            except Exception as e:
                print(f"✗ Failed to process article: {e}")
        return results

    def generate_report(self, results):
        """Print a readable report and the cost summary."""
        print("\n" + "=" * 80)
        print("NEWS SUMMARY REPORT")
        print("=" * 80)

        for i, result in enumerate(results, 1):
            print(f"\n{i}. {result['title']}")
            print(f"   Source: {result['source']} | Published: {result['published_at']}")
            print(f"   URL: {result['url']}")
            print(f"\n   SUMMARY ({result['summary_provider']}):")
            print(f"   {result['summary']}")
            print(f"\n   SENTIMENT ({result['sentiment_provider']}):")
            print(f"   {result['sentiment']}")
            print("\n" + "-" * 80)

        summary = self.llm_providers.cost_tracker.get_summary()
        print("\nCOST SUMMARY")
        print(f"Total requests: {summary['total_requests']}")
        print(f"Total cost: ${summary['total_cost']:.6f}")
        print(f"Total tokens: {summary['total_input_tokens'] + summary['total_output_tokens']}")
        print(f"  Input: {summary['total_input_tokens']}")
        print(f"  Output: {summary['total_output_tokens']}")
        print(f"Average cost per request: ${summary['average_cost']:.6f}")


# Quick test: runs only when you start this file directly
if __name__ == "__main__":
    summarizer = NewsSummarizer()

    print("Fetching news articles...")
    articles = summarizer.news_api.fetch_top_headlines(category="technology", max_articles=2)

    if not articles:
        print("No articles fetched. Check your NEWS_API_KEY.")
    else:
        results = summarizer.process_articles(articles)
        summarizer.generate_report(results)
        