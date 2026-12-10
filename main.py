
"""Main application for the multi-provider news summarizer."""

from config import get_settings
from news_api import fetch_top_headlines, NewsAPIError
from llm_providers import LLMProviders
from summarizer import NewsSummarizer


def normalize_articles(articles):
    """Convert NewsAPI article fields into the format used by the summarizer."""

    normalized = []

    for article in articles:
        source = article.get("source") or {}

        normalized.append({
            "title": article.get("title") or "Untitled",
            "description": article.get("description") or "",
            "content": article.get("content") or "",
            "url": article.get("url") or "",
            "source": (
                source.get("name", "Unknown")
                if isinstance(source, dict)
                else str(source)
            ),
            "published_at": article.get("publishedAt", ""),
        })

    return normalized


def main():
    """Run the news summarizer application."""

    print("\n" + "=" * 70)
    print("TWO BRAINS, ZERO SINGLE POINT OF FAILURE")
    print("MULTI-PROVIDER NEWS SUMMARIZER")
    print("=" * 70)

    try:
        # Step 1: Load configuration.
        print("\nLoading application configuration...")
        settings = get_settings()
        print("Configuration loaded successfully.")

        # Step 2: Ask for news preferences.
        country = input(
            "\nEnter country code (default: us): "
        ).strip().lower() or "us"

        page_size_input = input(
            "Number of articles (1-5, default: 5): "
        ).strip()

        page_size = int(page_size_input) if page_size_input else 5

        if not 1 <= page_size <= 5:
            raise ValueError("Please enter a number between 1 and 5.")

        # Step 3: Fetch news articles.
        print(f"\nFetching up to {page_size} headlines...")
        articles = fetch_top_headlines(
            settings,
            country=country,
            page_size=page_size,
        )

        if not articles:
            print("No news articles were returned.")
            return

        articles = normalize_articles(articles)
        print(f"Successfully retrieved {len(articles)} articles.")

        # Step 4: Initialize providers and summarizer.
        providers = LLMProviders(settings)
        summarizer = NewsSummarizer(providers)

        # Step 5: Summarize articles and analyze sentiment.
        results = summarizer.process_articles(articles)

        if not results:
            print("\nNo articles could be summarized successfully.")
            return

        # Step 6: Display results and cost information.
        summarizer.generate_report(results)

        print("\nApplication completed successfully.")

    except (ValueError, NewsAPIError, RuntimeError) as error:
        print(f"\nApplication error: {error}")

    except KeyboardInterrupt:
        print("\nApplication stopped by user.")

    except Exception as error:
        print(f"\nUnexpected application error: {error}")


if __name__ == "__main__":
    main()
