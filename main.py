"""Main application entry point."""

import asyncio


def main():
    """Prompt for news options, process the headlines, and print a report."""
    print("=" * 80)
    print("NEWS SUMMARIZER - Multi-Provider Edition")
    print("=" * 80)

    try:
        # Configuration is validated when the summarizer module loads.
        from summarizer import AsyncNewsSummarizer, NewsSummarizer

        category = input(
            "\nEnter news category (technology/business/health/general): "
        ).strip() or "technology"
        article_count = input("How many articles to process? (1-10): ").strip()
        try:
            num_articles = max(1, min(10, int(article_count)))
        except ValueError:
            num_articles = 3

        use_async = input("Use async processing? (y/n): ").strip().lower() == "y"
        summarizer = AsyncNewsSummarizer() if use_async else NewsSummarizer()

        print(f"\nFetching {num_articles} articles from category: {category}")
        articles = summarizer.news_api.fetch_top_headlines(
            category=category, max_articles=num_articles
        )
        if not articles:
            print("No articles fetched.")
            return 0

        if use_async:
            print(f"\nProcessing {len(articles)} articles concurrently...")
            results = asyncio.run(
                summarizer.process_articles_async(articles, max_concurrent=3)
            )
        else:
            print(f"\nProcessing {len(articles)} articles...")
            results = summarizer.process_articles(articles)

        summarizer.generate_report(results)
        print("\nProcessing complete!")
        return 0

    except (KeyboardInterrupt, EOFError):
        print("\nOperation cancelled by user.")
        return 0
    except Exception as error:
        print(f"\nError: {type(error).__name__}")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
