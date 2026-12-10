"""Main application for the news summarizer."""

import asyncio
import sys

from summarizer import (
    NewsSummarizer,
    AsyncNewsSummarizer
)


def main():

    print("=" * 70)
    print("NEWS SUMMARIZER - Multi-Provider Edition")
    print("=" * 70)

    try:

        # Ask the user for a news category
        category = input(
            "\nEnter news category "
            "(technology/business/health/general): "
        ).strip().lower()

        if not category:
            category = "technology"

        valid_categories = [
            "technology",
            "business",
            "health",
            "general",
            "science",
            "sports",
            "entertainment"
        ]

        if category not in valid_categories:

            print("Invalid category. Using technology.")

            category = "technology"

        # Ask how many articles to process
        num_articles = input(
            "How many articles to process? (1-10): "
        ).strip()

        try:

            num_articles = int(num_articles)

            num_articles = max(
                1, min(10, num_articles)
            )

        except ValueError:

            num_articles = 3

        # Ask whether to use asynchronous processing
        use_async = input(
            "Use async processing? (y/n): "
        ).strip().lower() == "y"

        print(
            f"\nFetching {num_articles} articles "
            f"from category: {category}"
        )

        # Select the summarizer
        if use_async:

            summarizer = AsyncNewsSummarizer()

        else:

            summarizer = NewsSummarizer()

        # Collect the news
        articles = summarizer.news_api.fetch_top_headlines(
            category=category,
            max_articles=num_articles
        )

        if not articles:

            print("No articles fetched.")

            return

        # Process the articles
        if use_async:

            print(
                f"Processing {len(articles)} "
                "articles concurrently..."
            )

            results = asyncio.run(
                summarizer.process_articles_async(
                    articles,
                    max_concurrent=3
                )
            )

        else:

            print(
                f"Processing {len(articles)} "
                "articles sequentially..."
            )

            results = summarizer.process_articles(
                articles
            )

        # Display the final report
        summarizer.generate_report(results)

        print(
            f"\nCompleted {len(results)} "
            f"of {len(articles)} articles."
        )

        if not results:

            print("No articles were processed successfully.")

            sys.exit(1)

        elif len(results) < len(articles):

            print("Some articles could not be processed.")

        else:

            print("Processing complete!")

    except KeyboardInterrupt:

        print("\nOperation cancelled by user.")

        sys.exit(0)

    except Exception as e:

        print(f"\nError: {e}")

        sys.exit(1)


if __name__ == "__main__":

    main()
    