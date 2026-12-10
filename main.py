"""Main application entry point."""
import asyncio
import sys
import time

from summarizer import AsyncNewsSummarizer, NewsSummarizer


def main():
    """Run the news summarizer interactively."""
    print("=" * 80)
    print("NEWS SUMMARIZER - Multi-Provider Edition (OpenAI + Cohere)")
    print("=" * 80)

    # Get user input
    category = input("\nEnter news category (technology/business/health/general): ").strip() or "technology"
    num_articles = input("How many articles to process? (1-10): ").strip()

    try:
        num_articles = max(1, min(10, int(num_articles)))  # Keep between 1 and 10
    except ValueError:
        num_articles = 3  # Default if the input is not a number

    use_async = input("Use async processing? (y/n): ").strip().lower() == "y"

    print(f"\nFetching {num_articles} articles from category: {category}")

    try:
        summarizer = AsyncNewsSummarizer() if use_async else NewsSummarizer()
        articles = summarizer.news_api.fetch_top_headlines(
            category=category,
            max_articles=num_articles,
        )

        if not articles:
            print("No articles found. Check your News API key or try another category.")
            return

        start = time.perf_counter()
        if use_async:
            print(f"\nProcessing {len(articles)} articles concurrently...")
            results = asyncio.run(summarizer.process_articles_async(articles, max_concurrent=3))
        else:
            print(f"\nProcessing {len(articles)} articles...")
            results = summarizer.process_articles(articles)
        elapsed = time.perf_counter() - start

        summarizer.generate_report(results)
        print(f"\n⏱  Processing time: {elapsed:.1f}s")
        print("\n✓ Processing complete!")

    except KeyboardInterrupt:
        print("\n\nOperation cancelled by user.")
        sys.exit(0)

    except Exception as e:
        print(f"\n✗ Error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()