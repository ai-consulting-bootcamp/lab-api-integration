"""Interactive entry point for the multi-provider news summarizer."""

import asyncio
import sys

from config import Config
from summarizer import AsyncNewsSummarizer, NewsSummarizer


def main() -> None:
    print("=" * 80 + "\nNEWS SUMMARIZER - Multi-Provider Edition\n" + "=" * 80)
    try:
        Config.validate()
        category = input("\nEnter news category (technology/business/health/general): ").strip() or "technology"
        try:
            count = max(1, min(10, int(input("How many articles to process? (1-10): ").strip())))
        except ValueError:
            count = 3
        use_async = input("Use async processing? (y/n): ").strip().lower() == "y"
        summarizer = AsyncNewsSummarizer() if use_async else NewsSummarizer()
        print(f"\nFetching {count} articles from category: {category}")
        articles = summarizer.news_api.fetch_top_headlines(category=category, max_articles=count)
        if not articles:
            print("No articles returned.")
            return
        print(f"\nProcessing {len(articles)} articles...")
        if use_async:
            results = asyncio.run(summarizer.process_articles_async(articles, max_concurrent=3))
        else:
            results = summarizer.process_articles(articles)
        summarizer.generate_report(results)
        print("\n✓ Processing complete!")
    except KeyboardInterrupt:
        print("\nOperation cancelled by user.")
        sys.exit(0)
    except Exception as exc:
        print(f"\n✗ Error: {exc}")
        sys.exit(1)


if __name__ == "__main__":
    main()
