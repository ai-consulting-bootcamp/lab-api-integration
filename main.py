"""Interactive synchronous and asynchronous entry point for the news summarizer."""

import asyncio
import time
from typing import Any

from config import Config, ConfigurationError
from news_api import NewsAPIError
from summarizer import AsyncNewsSummarizer, NewsSummarizer


def _format_cost(value: float | None, unavailable: bool = False) -> str:
    if value is None or unavailable:
        return "unavailable (not a confirmed zero cost)"
    return f"${value:,.8f} USD (estimated production cost)"


def _print_tokens(label: str, usage: dict[str, Any]) -> None:
    print(f"   {label} usage:")
    input_source = usage["input_token_source"]
    output_source = usage["output_token_source"]
    print(f"    Input tokens: {usage['input_tokens']:,} ({input_source})")
    print(f"    Output tokens: {usage['output_tokens']:,} ({output_source})")
    print(f"    Estimated cost: {_format_cost(usage['estimated_cost_usd'])}")


def _print_run(
    results: list[dict[str, Any]],
    report: dict[str, Any],
    *,
    mode: str,
    duration_seconds: float,
) -> None:
    print("\nNEWS SUMMARY REPORT")
    print("=" * 72)
    print(f"Execution mode: {mode}")
    if not results:
        print("No articles were processed successfully.")

    for index, result in enumerate(results, start=1):
        print(f"\n{index}. {result['title']}")
        print(f"   Source: {result['source']}")
        print(f"   Published: {result['published_at'] or 'Unknown'}")
        print(f"   URL: {result['url'] or 'Unavailable'}")
        print(f"   Summary provider: {result['summary_provider']}")
        print(f"   Summary: {result['summary']}")
        print(f"   Sentiment provider: {result['sentiment_provider']}")
        print(f"   Sentiment: {result['sentiment']}")
        print(
            f"   Confidence: {result['confidence']:g}% "
            "(model-reported, not calibrated)"
        )
        print(f"   Emotional tone: {result['emotional_tone']}")
        _print_tokens("Summary", result["usage"]["summary"])
        _print_tokens("Sentiment", result["usage"]["sentiment"])
        print(f"   Article estimated cost: {_format_cost(result['estimated_cost_usd'])}")

    if report["failures"]:
        print("\nArticle failures")
        for failure in report["failures"]:
            print(f"- {failure['title']}: {failure['error']}")
    if report["budget_blocked"]:
        print("Additional processing stopped by the configured budget safeguard.")
    if report["provider_access_blocked"]:
        print("Additional processing stopped after a provider access failure.")

    print("\nRUN TOTALS")
    print("=" * 72)
    print(f"Articles retrieved: {report['articles_retrieved']}")
    print(
        "Articles processed successfully: "
        f"{report['articles_processed_successfully']}"
    )
    print(f"Articles failed: {report['articles_failed']}")
    print(f"Provider requests: {report['total_requests']}")
    print(f"Input tokens: {report['total_input_tokens']:,}")
    print(f"Output tokens: {report['total_output_tokens']:,}")
    print(f"Estimated input tokens: {report['estimated_input_tokens']:,}")
    print(f"Estimated output tokens: {report['estimated_output_tokens']:,}")
    print(
        "Estimated production cost: "
        f"{_format_cost(report['estimated_production_cost_usd'], report['cost_unavailable'])}"
    )
    print(report["cost_note"])
    print("The local budget safeguard is per run and is not an external spending cap.")
    print(
        "Already-running requests may finish after the local budget safeguard "
        "blocks additional work."
    )
    print(f"Total processing duration: {duration_seconds:.2f} seconds")


def main() -> int:
    """Load config, select an execution mode, and print the run report."""
    print("NEWS SUMMARIZER")
    print("Available categories: technology, business, health, general")
    try:
        category = input("News category [technology]: ").strip().lower() or "technology"
        count_text = input("Number of articles (1-10) [3]: ").strip() or "3"
        mode_text = input("Use async processing? (y/N): ").strip().lower()
    except (EOFError, KeyboardInterrupt):
        print("Input cancelled.")
        return 130

    if category not in {"technology", "business", "health", "general"}:
        print("Choose technology, business, health, or general.")
        return 2
    try:
        article_count = int(count_text)
    except ValueError:
        print("Enter a whole number from 1 to 10.")
        return 2
    if not 1 <= article_count <= 10:
        print("Article count must be from 1 to 10.")
        return 2
    if mode_text not in {"", "n", "no", "y", "yes", "sync", "async"}:
        print("Choose y/n, sync, or async execution.")
        return 2
    mode = "async" if mode_text in {"y", "yes", "async"} else "sync"

    try:
        config = Config.from_env()
    except ConfigurationError as error:
        print(f"Configuration error: {error}")
        return 2
    except Exception as error:
        # Do not print an unexpected exception string because SDK or dotenv
        # errors can contain request details.
        print(f"Could not load configuration ({type(error).__name__}).")
        return 2

    summarizer: NewsSummarizer
    if mode == "async":
        summarizer = AsyncNewsSummarizer(config)
    else:
        summarizer = NewsSummarizer(config)
    print(f"\nFetching up to {article_count} {category} articles ({mode})...")
    started_at = time.monotonic()
    try:
        if mode == "async":
            results = asyncio.run(
                summarizer.run_async(
                    category=category,
                    max_articles=article_count,
                    max_concurrent=3,
                )
            )
        else:
            results = summarizer.run(category=category, max_articles=article_count)
    except NewsAPIError as error:
        print(f"News retrieval failed: {error}")
        return 1
    except Exception as error:
        print(f"News retrieval failed ({type(error).__name__}).")
        return 1

    duration_seconds = time.monotonic() - started_at
    _print_run(
        results,
        summarizer.generate_report(results),
        mode="asynchronous" if mode == "async" else "synchronous",
        duration_seconds=duration_seconds,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
