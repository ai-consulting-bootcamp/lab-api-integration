import os
import requests
import config


def fetch_articles(max_articles=3):
    response = requests.get(
        "https://newsapi.org/v2/top-headlines",
        headers={"X-Api-Key": os.getenv("NEWS_API_KEY")},
        params={
            "country": "us",
            "category": "technology",
            "pageSize": max_articles,
        },
        timeout=30,
    )

    response.raise_for_status()
    data = response.json()

    if data.get("status") != "ok":
        raise ValueError("NewsAPI kon geen artikelen ophalen.")

    return data.get("articles", [])


if __name__ == "__main__":
    articles = fetch_articles()
    if articles:
        first_article = articles[0]
        print("\nDESCRIPTION:", first_article.get("description"))
        print("\nCONTENT:", first_article.get("content"))
    for article in articles:
        print(article["title"])