"""Main application entry point."""
import asyncio
import sys

from config import Config
from summarizer import AsyncNewsSummarizer, NewsSummarizer


def main():
    """Run the news summarizer."""
    print("=" * 80)
    print("NEWS SUMMARIZER - Multi-Provider Edition")
    print("=" * 80)

    try:
        Config.validate()  # fail early, naming every missing key
    except ValueError as e:
        print(f"\n✗ {e}\nAdd the missing keys to your .env file (see .env.example).")
        sys.exit(1)

    category = input("\nEnter news category (technology/business/health/general): ").strip() or "technology"
    num_articles = input("How many articles to process? (1-10): ").strip()

    try:
        num_articles = max(1, min(10, int(num_articles)))  # clamp between 1 and 10
    except ValueError:
        num_articles = 3

    use_async = input("Use async processing? (y/n): ").strip().lower() == "y"

    print(f"\nFetching {num_articles} articles from category: {category}")

    try:
        summarizer = AsyncNewsSummarizer() if use_async else NewsSummarizer()
        articles = summarizer.news_api.fetch_top_headlines(category=category, max_articles=num_articles)

        if not articles:
            print("No articles fetched. Check your News API key or try another category.")
            sys.exit(1)

        print(f"\nProcessing {len(articles)} articles{' concurrently' if use_async else ''}...")
        if use_async:
            results = asyncio.run(summarizer.process_articles_async(articles, max_concurrent=3))
        else:
            results = summarizer.process_articles(articles)
        summarizer.generate_report(results)

        print("\n✓ Processing complete!")

    except KeyboardInterrupt:
        print("\n\nOperation cancelled by user.")
        sys.exit(0)

    except Exception as e:
        print(f"\n✗ Error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
