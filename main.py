"""CLI entry point for the news summarization and sentiment analysis tool."""
import argparse
import sys
from llm_providers import CostTracker, get_llm_provider
from news_api import NewsAPIClient
from summarizer import NewsSummarizer, build_fallback_provider


def parse_args(argv: list[str] = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Fetch news articles via NewsAPI, summarize with OpenAI (with fallback), and analyze sentiment with Cohere."
    )
    parser.add_argument(
        "-q", "--query",
        type=str,
        default=None,
        help="Search query or topic (e.g., 'artificial intelligence' or 'markets').",
    )
    parser.add_argument(
        "--country",
        type=str,
        default="us",
        help="Two-letter country code for top headlines (default: 'us').",
    )
    parser.add_argument(
        "-n", "--limit",
        type=int,
        default=5,
        help="Maximum number of articles to fetch and summarize (default: 5).",
    )
    parser.add_argument(
        "--provider",
        type=str,
        default="openai",
        choices=["openai", "cohere"],
        help="Primary LLM provider for summaries (default: 'openai').",
    )
    parser.add_argument(
        "--mode",
        type=str,
        default="digest",
        choices=["digest", "articles"],
        help="Output mode: 'digest' for a combined briefing or 'articles' for per-article summaries.",
    )
    parser.add_argument(
        "--everything",
        action="store_true",
        help="Search across all sources via NewsAPI 'everything' endpoint instead of top headlines.",
    )
    parser.add_argument(
        "--no-sentiment",
        action="store_true",
        help="Skip Cohere sentiment analysis in 'articles' mode.",
    )
    return parser.parse_args(argv)


def _resolve_sentiment_provider(primary_name: str, fallback_provider):
    """Ensure Cohere is used for sentiment analysis when available."""
    if (primary_name or "").strip().lower() == "cohere":
        return None
    if fallback_provider is not None and "cohere" in type(fallback_provider).__name__.lower():
        return fallback_provider
    try:
        return get_llm_provider("cohere")
    except Exception:
        return None


def main(argv: list[str] = None) -> int:
    args = parse_args(argv)

    if args.everything and not args.query:
        print("Error: --query is required when using --everything.", file=sys.stderr)
        return 1

    try:
        news_client = NewsAPIClient()
        cost_tracker = CostTracker()
        llm_provider = get_llm_provider(args.provider)
        fallback_provider = build_fallback_provider(args.provider)
        sentiment_provider = _resolve_sentiment_provider(args.provider, fallback_provider)

        summarizer = NewsSummarizer(
            provider=llm_provider,
            fallback_provider=fallback_provider,
            cost_tracker=cost_tracker,
            sentiment_provider=sentiment_provider,
        )

        if args.everything:
            raw_articles = news_client.search_everything(
                query=args.query,
                page_size=args.limit,
            )
        else:
            raw_articles = news_client.get_top_headlines(
                query=args.query,
                country=args.country,
                page_size=args.limit,
            )

        if not raw_articles:
            print("No articles returned from NewsAPI.")
            return 0

        print(f"\n=== News Summary ({args.provider}) ===")
        if args.mode == "digest":
            digest = summarizer.create_digest(
                raw_articles,
                topic=args.query,
                max_articles=args.limit,
            )
            print(digest)
            if not args.no_sentiment:
                sentiment = summarizer.analyze_sentiment(digest)
                print(f"\n=== Sentiment Analysis (cohere) ===\n{sentiment}")
        else:
            summaries = summarizer.summarize_batch(
                raw_articles,
                max_articles=args.limit,
                include_sentiment=not args.no_sentiment,
            )
            if not summaries:
                print("No valid articles with text available to summarize.")
                return 0
            for idx, item in enumerate(summaries, start=1):
                print(f"\n{idx}. {item['title']} ({item['source']})")
                print(f"   {item['summary']}")
                if "sentiment" in item:
                    print(f"   Sentiment (Cohere): {item['sentiment']}")
                print(f"   URL: {item['url']}")

        return 0
    except Exception as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
