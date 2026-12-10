
from unittest.mock import Mock, patch

import main


def test_normalize_articles():
    articles = [
        {
            "title": "Test headline",
            "description": "Test description",
            "content": "Test content",
            "source": {"name": "Test News"},
            "publishedAt": "2026-12-09",
            "url": "https://example.com",
        }
    ]

    result = main.normalize_articles(articles)

    assert result[0]["title"] == "Test headline"
    assert result[0]["source"] == "Test News"
    assert result[0]["published_at"] == "2026-12-09"


def test_main_runs_application_with_mocked_services():
    fake_settings = Mock()

    fake_articles = [
        {
            "title": "Test headline",
            "description": "Test description",
            "content": "Test content",
            "source": {"name": "Test News"},
            "publishedAt": "2026-12-09",
            "url": "https://example.com",
        }
    ]

    fake_results = [{"title": "Test headline"}]

    with patch.object(main, "get_settings", return_value=fake_settings), \
         patch.object(main, "fetch_top_headlines", return_value=fake_articles) as fetch, \
         patch.object(main, "LLMProviders") as providers_class, \
         patch.object(main, "NewsSummarizer") as summarizer_class, \
         patch("builtins.input", side_effect=["us", "1"]):

        summarizer = summarizer_class.return_value
        summarizer.process_articles.return_value = fake_results

        main.main()

        fetch.assert_called_once_with(
            fake_settings,
            country="us",
            page_size=1,
        )

        providers_class.assert_called_once_with(fake_settings)
        summarizer.process_articles.assert_called_once()
        summarizer.generate_report.assert_called_once_with(fake_results)


def test_main_handles_news_api_error():
    with patch.object(main, "get_settings", return_value=Mock()), \
         patch.object(
             main,
             "fetch_top_headlines",
             side_effect=main.NewsAPIError("Simulated connection failure"),
         ), \
         patch("builtins.input", side_effect=["us", "1"]):

        main.main()
