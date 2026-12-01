from news_api import fetch_articles
from summarizer import build_article_text, summarize_with_fallback
from llm_providers import (
    analyze_sentiment_with_cohere,
    get_session_cost_usd,
)


def main():
    articles = fetch_articles(max_articles=3)

    if not articles:
        print("Geen artikelen gevonden.")
        return

    for number, article in enumerate(articles, start=1):
        print(f"\n--- Artikel {number} ---")
        print("Titel:", article.get("title"))
        print("Bron:", article.get("url"))

        try:
            text = build_article_text(article)
            summary = summarize_with_fallback(text)
            sentiment = analyze_sentiment_with_cohere(summary)

            print("Samenvatting:", summary)
            print("Sentiment:", sentiment)

        except Exception as error:
            print(f"Verwerking mislukt: {type(error).__name__}")
            continue

    print(f"\nGeschatte kosten van deze run: ${get_session_cost_usd():.8f}")


if __name__ == "__main__":
    main()