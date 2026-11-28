"""Main application entry point: an interactive command-line news summarizer.

Run with:  python main.py
"""
import asyncio
import sys
import time

from config import Config
from llm_providers import BudgetExceededError
from summarizer import AsyncNewsSummarizer, NewsSummarizer

# Categories that NewsAPI's top-headlines endpoint accepts
VALID_CATEGORIES = ["business", "entertainment", "general", "health", "science", "sports", "technology"]
DEFAULT_CATEGORY = "technology"
DEFAULT_ARTICLES = 3


def ask_category():
    """Ask for a news category; fall back to the default if the input is invalid."""
    answer = input(f"\nEnter news category ({'/'.join(VALID_CATEGORIES)}): ").strip().lower()

    if not answer:  # user just pressed Enter
        return DEFAULT_CATEGORY
    if answer not in VALID_CATEGORIES:
        print(f"  '{answer}' is not a valid category -> using '{DEFAULT_CATEGORY}'")
        return DEFAULT_CATEGORY
    return answer


def ask_number_of_articles():
    """Ask how many articles to process; always returns a number between 1 and 10."""
    answer = input("How many articles to process? (1-10): ").strip()

    try:
        number = int(answer)
    except ValueError:  # not a number (e.g. "five" or empty input)
        print(f"  Not a number -> using {DEFAULT_ARTICLES}")
        return DEFAULT_ARTICLES

    # Clamp: max(1, ...) prevents values below 1, min(10, ...) prevents values above 10
    return max(1, min(10, number))


def main():
    """Run the news summarizer interactively."""
    print("=" * 80)
    print("NEWS SUMMARIZER - Multi-Provider Edition (OpenAI + Cohere)")
    print("=" * 80)

    try:
        # 1. Fail early with a clear message if an API key is missing
        Config.validate()

        # 2. Collect the user's choices
        category = ask_category()
        num_articles = ask_number_of_articles()
        use_async = input("Use async processing? (y/n): ").strip().lower() == "y"

        # 3. Pick the right summarizer (the async one inherits everything from the sync one)
        summarizer = AsyncNewsSummarizer() if use_async else NewsSummarizer()

        # 4. Fetch articles
        print(f"\nFetching {num_articles} articles from category: {category}")
        articles = summarizer.news_api.fetch_top_headlines(category=category, max_articles=num_articles)

        if not articles:
            # fetch_top_headlines already printed the reason (graceful degradation)
            print("No articles to process. Try another category or check your News API key.")
            return

        # 5. Process them - concurrently or one after another
        start = time.perf_counter()
        if use_async:
            print(f"\nProcessing {len(articles)} articles concurrently (max 3 at once)...")
            results = asyncio.run(summarizer.process_articles_async(articles, max_concurrent=3))
        else:
            print(f"\nProcessing {len(articles)} articles one after another...")
            results = summarizer.process_articles(articles)
        elapsed = time.perf_counter() - start

        # 6. Show the report
        summarizer.generate_report(results)
        print(f"\n⏱  Processing time ({'async' if use_async else 'sync'}): {elapsed:.1f}s")
        print(f"✓ Processing complete! {len(results)}/{len(articles)} articles processed.")

    except KeyboardInterrupt:
        # User pressed Ctrl+C -> exit quietly instead of showing a long traceback
        print("\n\nOperation cancelled by user.")
        sys.exit(0)  # exit code 0 = "ended normally"

    except BudgetExceededError as e:
        print(f"\n✗ {e}")
        print("  Increase DAILY_BUDGET in .env or process fewer articles.")
        sys.exit(1)  # exit code 1 = "ended with an error"

    except ValueError as e:
        # Raised by Config.validate() when an API key is missing
        print(f"\n✗ Configuration error: {e}")
        print("  Check that all API keys are set in your .env file.")
        sys.exit(1)

    except Exception as e:
        print(f"\n✗ Unexpected error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()