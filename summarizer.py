
import re
from html import unescape
from news_api import fetch_articles
###nieuwe regel
from llm_providers import (
    summarize_with_openai,
    summarize_with_cohere,
    analyze_sentiment_with_cohere,
    usage_records,
    get_session_cost_usd,
)
 

from openai import APIConnectionError, APIStatusError

def build_article_text(article):
    parts = [
        article.get("title"),
        article.get("description"),
        article.get("content"),
    ]

    text = "\n\n".join(part for part in parts if part)
    text = re.sub(r"<[^>]+>", " ", text)
    text = unescape(text)
    text = re.sub(r"\[\+\d+ chars\]", "", text)

    return text.strip()
#####nieuwe shitttttfallbackkk
def summarize_with_fallback(text):
    try:
        return summarize_with_openai(text)

    except APIConnectionError:
        print("OpenAI niet bereikbaar. Overschakelen naar Cohere.")
        return summarize_with_cohere(text)

    except APIStatusError as error:
        if error.status_code >= 500:
            print("OpenAI-serverstoring. Overschakelen naar Cohere.")
            return summarize_with_cohere(text)

        raise

if __name__ == "__main__":
    articles = fetch_articles(max_articles=1)

    if articles:
        text = build_article_text(articles[0])
        print(text)

        summary = summarize_with_fallback(text)
        print("\nSUMMARY:")
        print(summary)
        print("\nAantal tekens:", len(summary))
        sentiment = analyze_sentiment_with_cohere(summary)
        print("\nSENTIMENT:", sentiment)
        print("\nTOKEN GEBRUIK:")
        for record in usage_records:
            print(record)
        print(f"\nKosten (USD): ${get_session_cost_usd():.6f}")
    else:
        print("Geen artikelen gevonden.")