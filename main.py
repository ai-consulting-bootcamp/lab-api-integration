"""Main application for the AI news summarizer."""
from summarizer import NewsSummarizer


def main():
    print("=" * 60)
    print("AI NEWS SUMMARIZER")
    print("Powered by OpenAI, Cohere and NewsAPI")
    print("=" * 60)

    categories = [
        "general",
        "business",
        "technology",
        "science",
        "health",
        "entertainment",
        "sports"
    ]

    print("\nAvailable categories:")
    for category in categories:
        print(f"  - {category}")

    category = input("\nEnter category (default: technology): ").strip().lower()

    if not category:
        category = "technology"

    if category not in categories:
        print("Invalid category. Using technology.")
        category = "technology"

    try:
        count = int(input("Number of articles (1-10): ") or "3")
        count = max(1, min(count, 10))
    except ValueError:
        count = 3

    summarizer = NewsSummarizer()

    print(f"\nFetching {count} articles from {category}...")

    articles = summarizer.news_api.fetch_top_headlines(
        category=category,
        max_articles=count
    )

    if not articles:
        print("No articles found.")
        return

    results = summarizer.process_articles(articles)
    summarizer.generate_report(results)

    print("\nProcessing complete!")


if __name__ == "__main__":
    main()