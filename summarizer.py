#Part 4: News Summarizer Core Logic
#Step 7: Create Summarizer Module

import asyncio
"""News summarizer with multi-provider support (OpenAI + Google Gemini)."""
from news_api import NewsAPI
from llm_providers import LLMProviders


class NewsSummarizer:
    """Summarize news articles using multiple LLM providers."""

    def __init__(self):
        self.news_api = NewsAPI()
        self.llm_providers = LLMProviders()

    def summarize_article(self, article):
        """
        Summarize a single article and analyze its sentiment.

        Args:
            article: Article dictionary

        Returns:
            Dictionary with summary and sentiment
        """
        title = article.get("title") or "Untitled"
        description = article.get("description") or ""
        content = (article.get("content") or "")[:500]

        print(f"\nProcessing: {title[:60]}...")

        article_text = f"""Title: {title}
Description: {description}
Content: {content}"""

        # Step 1: Summarize with OpenAI (fast and cheap), fallback to Google Gemini
        summary_prompt = f"""Summarize this news article in 2-3 sentences:

{article_text}"""
        try:
            print("  → Summarizing with OpenAI...")
            summary = self.llm_providers.ask_openai(summary_prompt)
            print("  ✓ Summary generated")
        except Exception as e:
            print(f"  ✗ OpenAI summarization failed: {e}")
            print("  → Falling back to Google Gemini for summary...")
            summary = self.llm_providers.ask_gemini(summary_prompt)
            print("  ✓ Summary generated via fallback")

        # Step 2: Analyze sentiment with Google Gemini, fallback to OpenAI if needed
        sentiment_prompt = f"""Analyze the sentiment of this text: "{summary}"

Provide:
- Overall sentiment (positive/negative/neutral)
- Confidence (0-100%)
- Key emotional tone

Be concise (2-3 sentences)."""
        try:
            print("  → Analyzing sentiment with Google Gemini...")
            sentiment = self.llm_providers.ask_gemini(sentiment_prompt)
            print("  ✓ Sentiment analyzed")
        except Exception as e:
            print(f"  ✗ Google Gemini sentiment analysis failed: {e}")
            try:
                print("  → Falling back to OpenAI for sentiment...")
                sentiment = self.llm_providers.ask_openai(sentiment_prompt)
                print("  ✓ Sentiment analyzed via fallback")
            except Exception as e2:
                print(f"  ✗ OpenAI sentiment fallback also failed: {e2}")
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
        """
        Process multiple articles.

        Args:
            articles: List of article dictionaries

        Returns:
            List of processed articles
        """
        results = []

        for article in articles:
            try:
                result = self.summarize_article(article)
                results.append(result)
            except Exception as e:
                print(f"✗ Failed to process article: {e}")

        return results

    def generate_report(self, results):
        """Generate a summary report."""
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
        print("=" * 80)


if __name__ == "__main__":
    summarizer = NewsSummarizer()

    print("Fetching news articles...")
    articles = summarizer.news_api.fetch_top_headlines(category="technology", max_articles=2)

    if not articles:
        print("No articles fetched. Check your News API key.")
    else:
        print(f"\nProcessing {len(articles)} articles...")
        results = summarizer.process_articles(articles)
        summarizer.generate_report(results)

#Part 5: Async Processing (Optional Advanced Feature)
#Step 8: Add Async Support for Concurrent Processing (Optional - Advanced)

class AsyncNewsSummarizer(NewsSummarizer):
    """Async version for processing multiple articles concurrently."""

    async def summarize_article_async(self, article):
        """Async version of summarize_article."""
        return await asyncio.to_thread(self.summarize_article, article)

    async def process_articles_async(self, articles, max_concurrent=3):
        """
        Process articles concurrently.

        Args:
            articles: List of articles
            max_concurrent: Maximum concurrent processes

        Returns:
            List of results
        """
        semaphore = asyncio.Semaphore(max_concurrent)

        async def process_with_semaphore(article):
            async with semaphore:
                return await self.summarize_article_async(article)

        tasks = [process_with_semaphore(article) for article in articles]
        results = await asyncio.gather(*tasks, return_exceptions=True)

        valid_results = [r for r in results if not isinstance(r, Exception)]
        return valid_results


async def test_async():
    summarizer = AsyncNewsSummarizer()

    print("Fetching news articles...")
    articles = summarizer.news_api.fetch_top_headlines(category="technology", max_articles=5)

    if articles:
        print(f"\nProcessing {len(articles)} articles concurrently...")
        results = await summarizer.process_articles_async(articles, max_concurrent=3)
        summarizer.generate_report(results)


if __name__ == "__main__":
    asyncio.run(test_async())