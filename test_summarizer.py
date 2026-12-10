
from unittest.mock import Mock

from summarizer import NewsSummarizer


def sample_article():
    """Return a sample article without making an API request."""
    return {
        "title": "Renewable Energy Reaches New Record",
        "description": "Renewable energy production has increased.",
        "content": "Solar and wind power reached record levels this year.",
        "source": "Test News",
        "url": "https://example.com/news",
        "published_at": "2026-12-09",
    }


def test_openai_generates_summary_and_cohere_analyzes_sentiment():
    providers = Mock()
    providers.ask_openai.return_value = "Renewable energy reached record levels."
    providers.ask_cohere.return_value = "Positive sentiment, confidence 95%."

    summarizer = NewsSummarizer(providers)

    result = summarizer.summarize_article(sample_article())

    assert result["summary"] == "Renewable energy reached record levels."
    assert result["sentiment"] == "Positive sentiment, confidence 95%."
    assert result["summary_provider"] == "openai"

    providers.ask_openai.assert_called_once()
    providers.ask_cohere.assert_called_once()


def test_cohere_takes_over_when_openai_fails():
    providers = Mock()
    providers.ask_openai.side_effect = RuntimeError("OpenAI unavailable")
    providers.ask_cohere.side_effect = [
        "Cohere fallback summary.",
        "Neutral sentiment, confidence 80%.",
    ]

    summarizer = NewsSummarizer(providers)

    result = summarizer.summarize_article(sample_article())

    assert result["summary"] == "Cohere fallback summary."
    assert result["sentiment"] == "Neutral sentiment, confidence 80%."
    assert result["summary_provider"] == "cohere"

    providers.ask_openai.assert_called_once()
    assert providers.ask_cohere.call_count == 2


def test_sentiment_failure_returns_fallback_message():
    providers = Mock()
    providers.ask_openai.return_value = "The article summary."
    providers.ask_cohere.side_effect = RuntimeError("Cohere unavailable")

    summarizer = NewsSummarizer(providers)

    result = summarizer.summarize_article(sample_article())

    assert result["summary"] == "The article summary."
    assert result["sentiment"] == "Unable to analyze sentiment"
    assert result["summary_provider"] == "openai"


def test_article_is_skipped_when_both_summary_providers_fail():
    providers = Mock()
    providers.ask_openai.side_effect = RuntimeError("OpenAI unavailable")
    providers.ask_cohere.side_effect = RuntimeError("Cohere unavailable")

    summarizer = NewsSummarizer(providers)

    results = summarizer.process_articles([sample_article()])

    assert results == []


def test_processing_continues_after_an_article_fails():
    providers = Mock()

    # First article: both providers fail.
    # Second article: OpenAI and Cohere succeed.
    providers.ask_openai.side_effect = [
        RuntimeError("OpenAI unavailable"),
        "Second article summary.",
    ]
    providers.ask_cohere.side_effect = [
        RuntimeError("Cohere unavailable"),
        "Positive sentiment.",
    ]

    summarizer = NewsSummarizer(providers)

    articles = [
        sample_article(),
        {
            **sample_article(),
            "title": "A Second News Article",
        },
    ]

    results = summarizer.process_articles(articles)

    assert len(results) == 1
    assert results[0]["title"] == "A Second News Article"
    assert results[0]["summary"] == "Second article summary."
