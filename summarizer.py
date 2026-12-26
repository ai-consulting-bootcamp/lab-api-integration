"""Synchronous and bounded-concurrency news summarization workflows."""

from __future__ import annotations

import asyncio

from llm_providers import LLMProviders
from news_api import NewsAPI


class NewsSummarizer:
    def __init__(self, news_api: NewsAPI | None = None, llm_providers: LLMProviders | None = None):
        self.news_api = news_api or NewsAPI()
        self.llm_providers = llm_providers or LLMProviders()

    def summarize_article(self, article: dict[str, str]) -> dict[str, str]:
        print(f"\nProcessing: {article['title'][:60]}...")
        article_text = f"Title: {article['title']}\nDescription: {article['description']}\nContent: {article['content'][:500]}"
        summary_prompt = f"Summarize this news article in 2-3 sentences:\n\n{article_text}"
        try:
            print("  → Summarizing with OpenAI...")
            summary = self.llm_providers.ask_openai(summary_prompt)
            print("  ✓ Summary generated")
        except Exception as exc:
            print(f"  ✗ OpenAI failed ({exc}); using Anthropic fallback...")
            summary = self.llm_providers.ask_anthropic(summary_prompt)
        sentiment_prompt = f'Analyze the sentiment of this text: "{summary}". Provide overall sentiment, confidence (0-100%), and key emotional tone in 2-3 sentences.'
        try:
            print("  → Analyzing sentiment with Anthropic...")
            sentiment = self.llm_providers.ask_anthropic(sentiment_prompt)
            print("  ✓ Sentiment analyzed")
        except Exception as exc:
            print(f"  ✗ Sentiment analysis failed: {exc}")
            sentiment = "Unable to analyze sentiment"
        return {"title": article["title"], "source": article["source"], "url": article["url"], "summary": summary, "sentiment": sentiment, "published_at": article["published_at"]}

    def process_articles(self, articles: list[dict[str, str]]) -> list[dict[str, str]]:
        results = []
        for article in articles:
            try:
                results.append(self.summarize_article(article))
            except Exception as exc:
                print(f"✗ Failed to process article: {exc}")
        return results

    def generate_report(self, results: list[dict[str, str]]) -> None:
        print("\n" + "=" * 80 + "\nNEWS SUMMARY REPORT\n" + "=" * 80)
        for index, result in enumerate(results, 1):
            print(f"\n{index}. {result['title']}\n   Source: {result['source']} | Published: {result['published_at']}\n   URL: {result['url']}\n\n   SUMMARY:\n   {result['summary']}\n\n   SENTIMENT:\n   {result['sentiment']}")
        summary = self.llm_providers.cost_tracker.get_summary()
        print("\n" + "=" * 80 + f"\nCOST SUMMARY\nRequests: {summary['total_requests']}\nTotal cost: ${summary['total_cost']:.4f}\nTokens: {summary['total_input_tokens'] + summary['total_output_tokens']:,}\n" + "=" * 80)


class AsyncNewsSummarizer(NewsSummarizer):
    async def summarize_article_async(self, article: dict[str, str]) -> dict[str, str]:
        return await asyncio.to_thread(self.summarize_article, article)

    async def process_articles_async(self, articles: list[dict[str, str]], max_concurrent: int = 3) -> list[dict[str, str]]:
        semaphore = asyncio.Semaphore(max_concurrent)

        async def limited(article: dict[str, str]):
            async with semaphore:
                return await self.summarize_article_async(article)

        results = await asyncio.gather(*(limited(article) for article in articles), return_exceptions=True)
        return [result for result in results if not isinstance(result, Exception)]


if __name__ == "__main__":
    ConfigError = "Use main.py for a live run; tests use mocked providers."
    print(ConfigError)
