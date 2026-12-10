"""Main application entry point."""
import sys
from summarizer import NewsSummarizer, AsyncNewsSummarizer
import asyncio

# Categories accepted by NewsAPI's top-headlines endpoint
VALID_CATEGORIES = ["business", "entertainment", "general", "health", "science", "sports", "technology"]
DEFAULT_CATEGORY = "technology"

def main():
    """Run the news summarizer."""
    print("="*80)
    print("NEWS SUMMARIZER - Multi-Provider Edition")
    print("="*80)

    try:
        # Get user input (inside the try, so Ctrl+C here exits cleanly too)
        category = input(f"\nEnter news category ({'/'.join(VALID_CATEGORIES)}): ").strip().lower() or DEFAULT_CATEGORY
        if category not in VALID_CATEGORIES:
            print(f"✗ Unknown category '{category}'. Valid options: {', '.join(VALID_CATEGORIES)}")
            print(f"  Using '{DEFAULT_CATEGORY}' instead.")
            category = DEFAULT_CATEGORY

        num_articles = input("How many articles to process? (1-10): ").strip()
        try:
            num_articles = int(num_articles)
            num_articles = max(1, min(10, num_articles))  # Clamp between 1 and 10
        except ValueError:
            num_articles = 3

        use_async = input("Use async processing? (y/n): ").strip().lower() == 'y'

        print(f"\nFetching {num_articles} articles from category: {category}")

        # Fetch once; only the processing differs between sync and async
        summarizer = AsyncNewsSummarizer() if use_async else NewsSummarizer()
        articles = summarizer.news_api.fetch_top_headlines(
            category=category,
            max_articles=num_articles
        )

        if not articles:
            print(f"\n✗ No articles found for '{category}'. Check the category or your NewsAPI key.")
            sys.exit(1)

        if use_async:
            print(f"\nProcessing {len(articles)} articles concurrently...")
            results = asyncio.run(
                summarizer.process_articles_async(articles, max_concurrent=3)
            )
        else:
            print(f"\nProcessing {len(articles)} articles...")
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
