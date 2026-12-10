"""Main application entry point.

Run: python main.py
Asks for a category, a number of articles and sync/async, then prints the
report (summaries, sentiment, which provider did each step, and costs).
"""
import asyncio
import sys
import time

from summarizer import NewsSummarizer, AsyncNewsSummarizer

# Categories NewsAPI's top-headlines endpoint accepts
VALID_CATEGORIES = ["business", "entertainment", "general", "health", "science", "sports", "technology"]


def ask_category():
    """Ask for a category; fall back to technology if the input isn't valid."""
    category = input(f"\nEnter news category ({'/'.join(VALID_CATEGORIES)}): ").strip().lower() or "technology"
    # Decision: validate here. An unknown category makes NewsAPI return an
    # error, and the user would only see "0 articles" without knowing why.
    if category not in VALID_CATEGORIES:
        print(f"'{category}' is not a NewsAPI category, using 'technology'.")
        category = "technology"
    return category


def ask_number_of_articles():
    """Ask how many articles to process (1-10, default 3)."""
    answer = input("How many articles to process? (1-10): ").strip()
    try:
        return max(1, min(10, int(answer)))  # clamp between 1 and 10
    except ValueError:
        # Decision: catch only ValueError (not a bare `except:`), so real
        # problems like Ctrl+C are not silently swallowed.
        print("Not a number, using 3.")
        return 3


def main():
    """Run the news summarizer."""
    print("=" * 80)
    print("NEWS SUMMARIZER - Multi-Provider Edition")
    print("=" * 80)

    category = ask_category()
    num_articles = ask_number_of_articles()
    use_async = input("Use async processing? (y/n): ").strip().lower() == "y"

    print(f"\nFetching {num_articles} articles from category: {category}")

    try:
        summarizer = AsyncNewsSummarizer() if use_async else NewsSummarizer()
        articles = summarizer.news_api.fetch_top_headlines(
            category=category,
            max_articles=num_articles,
        )

        if not articles:
            # The template printed nothing here, so the run just ended silently
            print("No articles fetched. Check your NewsAPI key, quota or try another category.")
            sys.exit(1)

        start = time.time()
        if use_async:
            print(f"\nProcessing {len(articles)} articles concurrently...")
            results = asyncio.run(summarizer.process_articles_async(articles, max_concurrent=3))
        else:
            print(f"\nProcessing {len(articles)} articles...")
            results = summarizer.process_articles(articles)
        elapsed = time.time() - start

        summarizer.generate_report(results)
        mode = "async, max 3 at a time" if use_async else "sync, one at a time"
        print(f"\n⏱️  {len(results)}/{len(articles)} articles processed in {elapsed:.1f} seconds ({mode})")
        print("\n✓ Processing complete!")

    except KeyboardInterrupt:
        print("\n\nOperation cancelled by user.")
        sys.exit(0)

    except Exception as e:
        print(f"\n✗ Error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()