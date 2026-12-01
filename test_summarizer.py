"""Unit tests for the news summarizer pipeline."""
import unittest
from unittest.mock import MagicMock, patch
from llm_providers import BaseLLMProvider, CohereProvider, OpenAIProvider, get_llm_provider
from summarizer import NewsSummarizer


class DummyProvider(BaseLLMProvider):
    """Mock LLM provider for deterministic unit testing."""

    def __init__(self, canned_response: str = "Mocked summary output.", provider_label: str = "dummy"):
        super().__init__(rpm=600)
        self.canned_response = canned_response
        self.provider_label = provider_label
        self.calls = []

    def generate(self, prompt: str, system_prompt: str = "", max_tokens: int = 500) -> str:
        self.calls.append(
            {
                "provider_label": self.provider_label,
                "prompt": prompt,
                "system_prompt": system_prompt,
                "max_tokens": max_tokens,
            }
        )
        return self.canned_response


class TestNewsSummarizer(unittest.TestCase):
    """Tests for article normalization, summarization, sentiment routing, and digest generation."""

    def setUp(self):
        self.provider = DummyProvider("Concise test summary.", provider_label="summary")
        self.sentiment_provider = DummyProvider(
            "Positive — Optimistic outlook on semiconductor demand.",
            provider_label="sentiment",
        )
        self.summarizer = NewsSummarizer(
            provider=self.provider,
            sentiment_provider=self.sentiment_provider,
        )
        self.sample_articles = [
            {
                "title": "AI Chips Surge in Demand",
                "source": {"name": "Tech Daily"},
                "url": "https://example.com/ai-chips",
                "publishedAt": "2026-11-28T08:00:00Z",
                "description": "Semiconductor makers report record orders [+1420 chars]",
                "content": "Full coverage of global semiconductor demand [+2100 chars]",
            },
            {
                "title": "AI Chips Surge in Demand",
                "source": {"name": "Tech Daily"},
                "url": "https://example.com/ai-chips",  # duplicate URL
                "description": "Duplicate entry",
            },
            {
                "title": "[Removed]",
                "source": {"name": "[Removed]"},
                "url": "https://removed.com",
                "description": "[Removed]",
            },
            {
                "title": "Empty Body Article",
                "source": {"name": "Wire"},
                "url": "https://example.com/empty",
                "description": None,
                "content": "",
            },
        ]

    def test_prepare_articles_cleans_filters_and_deduplicates(self):
        prepared = NewsSummarizer.prepare_articles(self.sample_articles)
        self.assertEqual(len(prepared), 1)
        article = prepared[0]
        self.assertEqual(article["title"], "AI Chips Surge in Demand")
        self.assertEqual(article["source"], "Tech Daily")
        self.assertEqual(article["description"], "Semiconductor makers report record orders")
        self.assertEqual(article["content"], "Full coverage of global semiconductor demand")

    def test_summarize_batch_returns_structured_summaries(self):
        results = self.summarizer.summarize_batch(
            self.sample_articles,
            max_articles=3,
            include_sentiment=False,
        )
        self.assertEqual(len(results), 1)
        self.assertEqual(results[0]["summary"], "Concise test summary.")
        self.assertEqual(results[0]["url"], "https://example.com/ai-chips")
        self.assertNotIn("sentiment", results[0])
        self.assertEqual(len(self.provider.calls), 1)
        self.assertEqual(len(self.sentiment_provider.calls), 0)

    def test_summarize_batch_includes_sentiment_when_enabled(self):
        results = self.summarizer.summarize_batch(
            self.sample_articles,
            max_articles=3,
            include_sentiment=True,
        )
        self.assertEqual(len(results), 1)
        self.assertEqual(results[0]["summary"], "Concise test summary.")
        self.assertIn("Positive", results[0]["sentiment"])
        self.assertEqual(len(self.provider.calls), 1)
        self.assertEqual(len(self.sentiment_provider.calls), 1)

    def test_analyze_sentiment_uses_sentiment_provider(self):
        result = self.summarizer.analyze_sentiment("AI chip orders surged across major suppliers.")
        self.assertIn("Positive", result)
        self.assertEqual(len(self.sentiment_provider.calls), 1)
        self.assertEqual(len(self.provider.calls), 0)

    def test_create_digest_handles_empty_articles(self):
        output = self.summarizer.create_digest([])
        self.assertEqual(output, "No valid articles available to summarize.")
        self.assertEqual(len(self.provider.calls), 0)

    def test_create_digest_generates_combined_summary(self):
        output = self.summarizer.create_digest(self.sample_articles, topic="Semiconductors")
        self.assertEqual(output, "Concise test summary.")
        self.assertIn("Semiconductors", self.provider.calls[0]["prompt"])
        self.assertIn("AI Chips Surge in Demand", self.provider.calls[0]["prompt"])

    @patch("llm_providers.OpenAI")
    def test_get_llm_provider_openai(self, mock_openai):
        mock_openai.return_value = MagicMock()
        provider = get_llm_provider("openai")
        self.assertIsInstance(provider, OpenAIProvider)

    @patch("llm_providers.cohere.ClientV2")
    def test_get_llm_provider_cohere(self, mock_cohere):
        mock_cohere.return_value = MagicMock()
        provider = get_llm_provider("cohere")
        self.assertIsInstance(provider, CohereProvider)

    def test_get_llm_provider_invalid_raises(self):
        with self.assertRaises(ValueError):
            get_llm_provider("unknown-provider")


if __name__ == "__main__":
    unittest.main()
