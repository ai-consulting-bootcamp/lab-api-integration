"""News summarizer with multi-provider support."""

import asyncio
from news_api import NewsAPI
from llm_providers import LLMProviders, BudgetExceeded


class NewsSummarizer:
    """Summarize news using OpenAI and Cohere."""

    def __init__(self):

        self.news_api = NewsAPI()
        self.llm_providers = LLMProviders()

    def summarize_article(self, article):

        print(f"\nProcessing: {article['title'][:60]}...")

        # Prepare the article
        article_text = f"""
Title: {article['title']}
Description: {article['description']}
Content: {(article.get('content') or '')[:500]}
"""

        # Create the summary prompt
        summary_prompt = f"""
Summarize this news article in 2-3 sentences.

Use only the information provided.
Do not invent missing information.

{article_text}
"""

        # Ask OpenAI first, with Cohere as backup
        result = self.llm_providers.ask_with_fallback(
            summary_prompt,
            primary="openai"
        )

        summary = result["response"]

        print(
            f"Summary generated using {result['provider']}"
        )

        # Create the sentiment prompt
        sentiment_prompt = f"""
Analyze the sentiment of this text:

{summary}

Provide:
- Overall sentiment: positive, negative or neutral
- Confidence: 0-100%
- Key emotional tone

Be concise.
"""

        # Ask Cohere to analyze sentiment
        try:

            print("Analyzing sentiment with Cohere...")

            sentiment = self.llm_providers.ask_cohere(
                sentiment_prompt
            )

            print("Sentiment analyzed")

        except BudgetExceeded:
            raise

        except Exception as e:

            print(f"Cohere sentiment analysis failed: {e}")

            sentiment = "Unable to analyze sentiment"

        # Return the completed article
        return {
            "title": article["title"],
            "source": article["source"],
            "url": article["url"],
            "summary": summary,
            "sentiment": sentiment,
            "published_at": article["published_at"]
        }

    def process_articles(self, articles):

        results = []

        for article in articles:

            try:

                result = self.summarize_article(article)

                results.append(result)

            except BudgetExceeded as e:

                print(f"Budget limit reached: {e}")
                break

            except Exception as e:

                print(f"Failed to process article: {e}")

        return results

    def generate_report(self, results):

        print("\n" + "=" * 70)
        print("NEWS SUMMARY REPORT")
        print("=" * 70)

        for i, result in enumerate(results, 1):

            print(f"\n{i}. {result['title']}")

            print(f"Source: {result['source']}")

            print(f"Published: {result['published_at']}")

            print(f"URL: {result['url']}")

            print("\nSUMMARY:")

            print(result["summary"])

            print("\nSENTIMENT:")

            print(result["sentiment"])

            print("-" * 70)

        # Display estimated API costs
        summary = self.llm_providers.cost_tracker.get_summary()

        print("\n" + "=" * 70)
        print("COST SUMMARY")
        print("=" * 70)

        print(
            f"Total requests: {summary['total_requests']}"
        )

        print(
            f"Total estimated cost: ${summary['total_cost']:.4f}"
        )

        print(
            f"Input tokens: {summary['total_input_tokens']}"
        )

        print(
            f"Output tokens: {summary['total_output_tokens']}"
        )

        print(
            f"Average cost per request: "
            f"${summary['average_cost']:.6f}"
        )

        print("=" * 70)


# Test the module
if __name__ == "__main__":

    summarizer = NewsSummarizer()

    print("Fetching news articles...")

    articles = summarizer.news_api.fetch_top_headlines(
        category="technology",
        max_articles=2
    )

    if not articles:

        print("No articles fetched. Check your NewsAPI setup.")

    else:

        results = summarizer.process_articles(articles)

        summarizer.generate_report(results)


class AsyncNewsSummarizer(NewsSummarizer):
    """Async version for processing multiple articles concurrently."""

    async def summarize_article_async(self, article):
        """Async version of summarize_article."""

        return await asyncio.to_thread(
            self.summarize_article, article
        )

    async def process_articles_async(self, articles, max_concurrent=3):
        """Process multiple articles concurrently."""

        semaphore = asyncio.Semaphore(max_concurrent)

        async def process_with_semaphore(article):
            async with semaphore:
                return await self.summarize_article_async(article)

        tasks = [
            process_with_semaphore(article)
            for article in articles
        ]

        results = await asyncio.gather(
            *tasks, return_exceptions=True
        )

        valid_results = [
            r for r in results
            if not isinstance(r, Exception)
        ]

        return valid_results
    