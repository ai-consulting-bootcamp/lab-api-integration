"""Main application: interactive multi-provider news summarizer."""
from summarizer import NewsSummarizer

CATEGORIES = ["business", "entertainment", "general", "health", "science", "sports", "technology"]


def ask_category():
    """Ask the user for a news category (Enter = technology)."""
    print("Categories:", ", ".join(CATEGORIES))
    while True:
        choice = input("Choose a category [technology]: ").strip().lower()
        if choice == "":
            return "technology"
        if choice in CATEGORIES:
            return choice
        print("✗ Not a valid category, please try again.")


def ask_number_of_articles():
    """Ask how many articles to process (1-10, Enter = 3)."""
    while True:
        choice = input("How many articles? (1-10) [3]: ").strip()
        if choice == "":
            return 3
        if choice.isdigit() and 1 <= int(choice) <= 10:
            return int(choice)
        print("✗ Please type a number from 1 to 10.")


def main():
    print("=" * 80)
    print("MULTI-PROVIDER NEWS SUMMARIZER (OpenAI + Cohere)")
    print("=" * 80)

    category = ask_category()
    max_articles = ask_number_of_articles()

    summarizer = NewsSummarizer()

    print(f"\nFetching {max_articles} '{category}' articles...")
    articles = summarizer.news_api.fetch_top_headlines(category=category, max_articles=max_articles)

    if not articles:
        print("No articles found. Check your NEWS_API_KEY or try another category.")
        return

    results = summarizer.process_articles(articles)

    if not results:
        print("No articles could be processed. Check your API keys and credit.")
        return

    summarizer.generate_report(results)
    print(f"\n✓ Done: processed {len(results)} of {len(articles)} articles.")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\nStopped by user.")
        