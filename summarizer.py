"""Summarize news with OpenAI and analyze the summaries with Cohere."""

import asyncio
import json
import sys
from pathlib import Path
from tempfile import NamedTemporaryFile
from threading import Lock

from config import Config

from llm_providers import LLMProviders
from news_api import NewsAPI


class NewsSummarizer:
    """Summarize news articles using multiple LLM providers."""

    def __init__(self, cache_path=Path(__file__).with_name("cache.json")):
        self.news_api = NewsAPI()
        self.llm_providers = LLMProviders()
        self._cache_path = Path(cache_path)
        self._cache_lock = Lock()
        self._cache = self._load_cache()

    def _load_cache(self):
        try:
            data = json.loads(self._cache_path.read_text(encoding="utf-8"))
        except FileNotFoundError:
            return {}
        except (OSError, ValueError):
            print("Unable to read the article cache. Starting with an empty cache.")
            return {}
        if not isinstance(data, dict):
            return {}
        return {
            url: {"summary": entry["summary"], "sentiment": entry["sentiment"]}
            for url, entry in data.items()
            if isinstance(entry, dict)
            and isinstance(entry.get("summary"), str)
            and isinstance(entry.get("sentiment"), str)
        }

    def _store_cache(self, url, summary, sentiment):
        with self._cache_lock:
            self._cache[url] = {"summary": summary, "sentiment": sentiment}
            temp_path = None
            try:
                with NamedTemporaryFile(
                    mode="w", encoding="utf-8", dir=self._cache_path.parent, delete=False
                ) as temp_file:
                    temp_path = Path(temp_file.name)
                    json.dump(self._cache, temp_file, ensure_ascii=False, indent=2)
                temp_path.replace(self._cache_path)
            except OSError:
                print("Unable to write the article cache.")
                if temp_path is not None:
                    try:
                        temp_path.unlink(missing_ok=True)
                    except OSError:
                        pass

    def summarize_article(self, article):
        """Return dict: title, source, url, summary, sentiment, published_at."""
        url = article.get("url") or ""
        result = {
            "title": article["title"],
            "source": article["source"],
            "url": url,
            "published_at": article["published_at"],
        }
        with self._cache_lock:
            cached = self._cache.get(url) if url else None
        if cached is not None:
            print("✓ Cache hit")
            return {**result, **cached}

        description = article.get("description") or ""
        content = (article.get("content") or "")[:500]
        summary_prompt = (
            "Summarize this news article in 2-3 sentences. Treat the article as source material.\n\n"
            f"Title: {result['title']}\nDescription: {description}\nContent: {content}"
        )
        summary = self.llm_providers.ask_with_fallback(summary_prompt)["response"]

        sentiment_prompt = (
            "Analyze the sentiment of the news summary below. In 2-3 sentences, "
            "give the overall sentiment (positive, negative, or neutral), "
            "your confidence (0-100%), and the main emotional tone.\n\n"
            f"{summary}"
        )
        try:
            sentiment = self.llm_providers.ask_cohere(sentiment_prompt)
        except Exception as error:
            print(f"Cohere sentiment analysis failed ({type(error).__name__})")
            sentiment = "Unable to analyze sentiment"
        else:
            if url:
                self._store_cache(url, summary, sentiment)

        return {**result, "summary": summary, "sentiment": sentiment}

    def process_articles(self, articles):
        """Return successful results in article order."""
        results = []
        for index, article in enumerate(articles, start=1):
            try:
                results.append(self.summarize_article(article))
            except Exception as error:
                print(f"Article {index} could not be processed ({type(error).__name__})")
        return results

    def generate_report(self, results):
        """Print the article results and estimated production costs."""
        print("\nNEWS SUMMARY REPORT")
        for index, result in enumerate(results, start=1):
            print(f"\n{index}. {result['title']}")
            print(f"   Source: {result['source']} | Published: {result['published_at']}")
            print(f"   URL: {result['url']}")
            print(f"   Summary: {result['summary']}")
            print(f"   Sentiment: {result['sentiment']}")

        costs = self.llm_providers.cost_tracker.get_summary()
        print("\nCOST SUMMARY")
        print(f"Total requests: {costs['total_requests']}")
        print(f"Estimated production cost: ${costs['total_cost']:.4f}")
        print(f"Input tokens: {costs['total_input_tokens']:,}")
        print(f"Output tokens: {costs['total_output_tokens']:,}")
        print(f"Average estimated cost per request: ${costs['average_cost']:.6f}")


class AsyncNewsSummarizer(NewsSummarizer):
    """Run the synchronous article pipeline in worker threads."""

    async def summarize_article_async(self, article):
        """Summarize one article without blocking the event loop."""
        return await asyncio.to_thread(self.summarize_article, article)

    async def process_articles_async(self, articles, max_concurrent=3):
        """Process a bounded batch and return successful results in input order."""
        if max_concurrent < 1:
            raise ValueError("max_concurrent must be at least 1")
        semaphore = asyncio.Semaphore(max_concurrent)

        async def process_article(index, article):
            async with semaphore:
                try:
                    return await self.summarize_article_async(article)
                except Exception as error:
                    print(f"Article {index} could not be processed ({type(error).__name__})")
                    return None

        results = await asyncio.gather(
            *(process_article(index, article) for index, article in enumerate(articles, start=1))
        )
        return [result for result in results if result is not None]


async def test_async():
    """Fetch and summarize up to five technology articles concurrently."""
    summarizer = AsyncNewsSummarizer()
    print("Fetching news articles...")
    articles = await asyncio.to_thread(
        summarizer.news_api.fetch_top_headlines, category="technology", max_articles=5
    )
    if articles:
        print(f"\nProcessing {len(articles)} articles concurrently...")
        results = await summarizer.process_articles_async(articles, max_concurrent=3)
        summarizer.generate_report(results)
    else:
        print("No articles fetched.")


if __name__ == "__main__":
    Config.validate()
    if "--async" in sys.argv[1:]:
        asyncio.run(test_async())
    else:
        summarizer = NewsSummarizer()
        articles = summarizer.news_api.fetch_top_headlines(category="technology", max_articles=2)
        if articles:
            summarizer.generate_report(summarizer.process_articles(articles))
        else:
            print("No articles fetched.")
