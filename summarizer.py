"""News summarizer with multi-provider support."""
import asyncio

from config import Config
from llm_providers import LLMProviders
from news_api import NewsAPI


class NewsSummarizer:
    """Summarize news articles using multiple LLM providers."""

    def __init__(self):
        self.news_api = NewsAPI()
        self.llm_providers = LLMProviders()

    def summarize_article(self, article):
        """Summarize one article (OpenAI) and analyze its sentiment (Cohere).

        Returns a dictionary with title, source, url, summary, sentiment, published_at.
        """
        title = article.get("title") or ""
        print(f"\nProcessing: {title[:60]}...")

        # Prepare text for summarization (fields can be None, so use "or")
        article_text = (
            f"Title: {title}\n"
            f"Description: {article.get('description') or ''}\n"
            f"Content: {(article.get('content') or '')[:500]}"
        )

        summary_prompt = f"Summarize this news article in 2-3 sentences:\n\n{article_text}"

        # Step 1: summary with OpenAI (fast and cheap), Cohere as fallback
        try:
            print("  → Summarizing with OpenAI...")
            summary = self.llm_providers.ask_openai(summary_prompt)
            print("  ✓ Summary generated")
        except Exception as e:
            print(f"  ✗ OpenAI summarization failed: {e}")
            print("  → Falling back to Cohere for summary...")
            summary = self.llm_providers.ask_cohere(summary_prompt)

        # Step 2: sentiment with Cohere. Input = the OpenAI summary.
        sentiment_prompt = f"""Analyze the sentiment of this text: "{summary}"

Reply with exactly one line in this format and nothing else:
sentiment: <positive|negative|neutral> | confidence: <0-100>% | tone: <2-4 words>

Example:
sentiment: positive | confidence: 90% | tone: excited, optimistic"""

        try:
            print("  → Analyzing sentiment with Cohere...")
            sentiment = self.llm_providers.ask_cohere(sentiment_prompt)
            sentiment = sentiment.replace("**", "").replace("\n", " ").strip()
            print("  ✓ Sentiment analyzed")
        except Exception as e:
            print(f"  ✗ Cohere sentiment analysis failed: {e}")
            sentiment = "Unable to analyze sentiment"

        return {
            "title": title,
            "source": article.get("source", "Unknown"),
            "url": article.get("url", ""),
            "summary": summary,
            "sentiment": sentiment,
            "published_at": article.get("published_at", ""),
        }

    def process_articles(self, articles):
        """Process articles one by one; one failure does not stop the others."""
        results = []
        for article in articles:
            try:
                results.append(self.summarize_article(article))
            except Exception as e:
                print(f"✗ Failed to process article: {e}")
        return results

    def generate_report(self, results):
        """Print a summary report and the cost summary."""
        print("\n" + "=" * 80)
        print("NEWS SUMMARY REPORT")
        print("=" * 80)

        for i, result in enumerate(results, 1):
            print(f"\n{i}. {result['title']}")
            print(f"   Source: {result['source']} | Published: {result['published_at']}")
            print(f"   URL: {result['url']}")
            print("\n   SUMMARY:")
            print(f"   {result['summary']}")
            print("\n   SENTIMENT:")
            print(f"   {result['sentiment']}")
            print(f"\n   {'-' * 76}")

        summary = self.llm_providers.cost_tracker.get_summary()
        print("\n" + "=" * 80)
        print("COST SUMMARY")
        print("=" * 80)
        print(f"Total requests: {summary['total_requests']}")
        print(f"Total cost: ${summary['total_cost']:.4f}")
        print(f"Total tokens: {summary['total_input_tokens'] + summary['total_output_tokens']:,}")
        print(f"  Input: {summary['total_input_tokens']:,}")
        print(f"  Output: {summary['total_output_tokens']:,}")
        print(f"Average cost per request: ${summary['average_cost']:.6f}")
        print(f"Daily budget: ${Config.DAILY_BUDGET:.2f}")
        print("=" * 80)


class AsyncNewsSummarizer(NewsSummarizer):
    """Process several articles at the same time (threads, not true async I/O)."""

    async def summarize_article_async(self, article):
        """Run the sync summarize_article in a worker thread."""
        return await asyncio.to_thread(self.summarize_article, article)

    async def process_articles_async(self, articles, max_concurrent=3):
        """Process articles concurrently; return the successful results."""
        semaphore = asyncio.Semaphore(max_concurrent)

        async def process_with_semaphore(article):
            async with semaphore:
                return await self.summarize_article_async(article)

        tasks = [process_with_semaphore(article) for article in articles]
        results = await asyncio.gather(*tasks, return_exceptions=True)

        valid_results = []
        for result in results:
            if isinstance(result, Exception):
                print(f"✗ Failed to process article: {result}")
            else:
                valid_results.append(result)
        return valid_results


# Test the module (Checkpoint 4)
if __name__ == "__main__":
    Config.validate()
    summarizer = NewsSummarizer()

    print("Fetching news articles...")
    articles = summarizer.news_api.fetch_top_headlines(category="technology", max_articles=2)

    if not articles:
        print("No articles fetched. Check your News API key.")
    else:
        print(f"\nProcessing {len(articles)} articles...")
        results = summarizer.process_articles(articles)
        summarizer.generate_report(results)
