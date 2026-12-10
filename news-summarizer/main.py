"""Main application entry point."""

import sys
import asyncio
import time

from config import Config

from summarizer import (
    NewsSummarizer,
    AsyncNewsSummarizer
)

from llm_providers import BudgetExceededError


def main():
    """Run the interactive news summarizer."""

    print("=" * 80)
    print("NEWS SUMMARIZER - Multi-Provider Edition")
    print("OpenAI + Cohere + NewsAPI")
    print("=" * 80)

    try:

        # Step 1: Validate configuration

        Config.validate()

        # Step 2: Get user input

        valid_categories = [
            "technology",
            "business",
            "health",
            "general",
            "science",
            "sports",
            "entertainment"
        ]

        category = input(
            "\nEnter news category "
            "(technology/business/health/general/"
            "science/sports/entertainment): "
        ).strip().lower() or "technology"

        while category not in valid_categories:

            print("Invalid category. Please try again.")

            category = input(
                "Enter a valid news category: "
            ).strip().lower()

        # Get number of articles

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

            print("Using default: 3 articles")

        # Select processing mode

        mode = input(
            "Use async processing? (y/n): "
        ).strip().lower() or "n"

        while mode not in ["y", "n"]:

            mode = input(
                "Please enter y or n: "
            ).strip().lower()

        use_async = mode == "y"

        # Step 3: Initialize summarizer

        if use_async:

            summarizer = AsyncNewsSummarizer()

            processing_mode = "Asynchronous"

        else:

            summarizer = NewsSummarizer()

            processing_mode = "Synchronous"

        # Display selected configuration

        print("\n" + "-" * 80)
        print("RUN CONFIGURATION")
        print("-" * 80)

        print(f"Category: {category}")
        print(f"Requested articles: {num_articles}")
        print(f"Processing mode: {processing_mode}")

        print(f"OpenAI model: {Config.OPENAI_MODEL}")
        print(f"Cohere model: {Config.COHERE_MODEL}")

        print(
            f"Estimated budget limit: "
            f"${Config.DAILY_BUDGET:.2f}"
        )

        if use_async:

            print("Maximum concurrent articles: 3")

        # Step 4: Fetch news articles

        print(
            f"\nFetching {num_articles} articles "
            f"from category: {category}"
        )

        articles = summarizer.news_api.fetch_top_headlines(
            category=category,
            max_articles=num_articles
        )

        if not articles:

            print(
                "No articles retrieved. "
                "Check NewsAPI connectivity or availability."
            )

            return 1

        # Step 5: Process articles

        start = time.perf_counter()

        if use_async:

            print(
                f"\nProcessing {len(articles)} "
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
                f"\nProcessing {len(articles)} "
                "articles sequentially..."
            )

            results = summarizer.process_articles(
                articles
            )

        elapsed = time.perf_counter() - start

        # Step 6: Generate report

        summarizer.generate_report(results)

        # Step 7: Display final execution metrics

        successful = sum(
            result["status"] == "success"
            for result in results
        )

        failed = sum(
            result["status"] == "failed"
            for result in results
        )

        success_rate = (
            successful / len(articles) * 100
        )

        print("\n" + "=" * 80)
        print("FINAL EXECUTION SUMMARY")
        print("=" * 80)

        print(f"Processing mode: {processing_mode}")
        print(f"Articles retrieved: {len(articles)}")
        print(f"Successful articles: {successful}")
        print(f"Failed articles: {failed}")
        print(f"Success rate: {success_rate:.1f}%")
        print(f"Processing time: {elapsed:.2f} seconds")

        total_cost = (
            summarizer.llm_providers
            .cost_tracker.get_total_cost()
        )

        print(
            f"Total estimated cost: "
            f"${total_cost:.6f}"
        )

        if successful > 0:

            print(
                f"Estimated cost per successful article: "
                f"${total_cost / successful:.6f}"
            )

        print("=" * 80)

        if successful == len(articles):

            print("\nProcessing completed successfully.")

            return 0

        elif successful > 0:

            print("\nProcessing completed with some failures.")

            return 1

        else:

            print("\nNo articles were processed successfully.")

            return 1

    except KeyboardInterrupt:

        print("\nOperation cancelled by user.")

        return 130

    except BudgetExceededError as error:

        print(f"\nBudget protection: {error}")

        return 1

    except Exception as error:

        print(
            f"\nApplication error: "
            f"{type(error).__name__}"
        )

        return 1


if __name__ == "__main__":

    sys.exit(main())