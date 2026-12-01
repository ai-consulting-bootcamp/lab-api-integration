"""News article preparation, summarization, sentiment analysis, fallback handling, and digest generation."""
import re
from typing import Optional
from llm_providers import BaseLLMProvider, CostTracker, get_llm_provider


class NewsSummarizer:
    """Prepares news items, summarizes via primary LLM with fallback, and analyzes sentiment via Cohere."""

    SYSTEM_PROMPT = (
        "You are a precise news editor. Summarize only facts present in the provided "
        "article text. Do not invent details or external claims."
    )
    SENTIMENT_SYSTEM_PROMPT = (
        "You are an analytical news editor specializing in tone, framing, and emotional nuance. "
        "Analyze only the provided text without inventing facts."
    )
    _TRUNCATION_SUFFIX_RE = re.compile(r"\s*\[\+\d+\s+chars?\]\s*$", re.IGNORECASE)

    def __init__(
        self,
        provider: BaseLLMProvider,
        fallback_provider: Optional[BaseLLMProvider] = None,
        cost_tracker: Optional[CostTracker] = None,
        sentiment_provider: Optional[BaseLLMProvider] = None,
    ):
        self.provider = provider
        self.cost_tracker = cost_tracker or getattr(provider, "cost_tracker", CostTracker())
        self.provider.cost_tracker = self.cost_tracker
        self.fallback_provider = fallback_provider
        if self.fallback_provider is not None:
            self.fallback_provider.cost_tracker = self.cost_tracker
        self.sentiment_provider = sentiment_provider
        if self.sentiment_provider is not None:
            self.sentiment_provider.cost_tracker = self.cost_tracker

    @classmethod
    def _clean_text(cls, value: Optional[str]) -> str:
        if not value or not isinstance(value, str):
            return ""
        cleaned = cls._TRUNCATION_SUFFIX_RE.sub("", value).strip()
        if cleaned.lower() == "[removed]":
            return ""
        return " ".join(cleaned.split())

    @classmethod
    def prepare_articles(cls, raw_articles: list[dict]) -> list[dict]:
        """Filter invalid/removed items, deduplicate by URL/title, and normalize fields."""
        if not raw_articles:
            return []

        seen_keys: set[str] = set()
        prepared: list[dict] = []

        for raw in raw_articles:
            if not isinstance(raw, dict):
                continue

            title = cls._clean_text(raw.get("title"))
            description = cls._clean_text(raw.get("description"))
            content = cls._clean_text(raw.get("content"))
            url = (raw.get("url") or "").strip()

            source_field = raw.get("source")
            if isinstance(source_field, dict):
                source = cls._clean_text(source_field.get("name")) or "Unknown"
            else:
                source = cls._clean_text(source_field) or "Unknown"

            if not title or not (description or content):
                continue

            dedupe_key = url.lower() if url else f"{title.lower()}::{source.lower()}"
            if dedupe_key in seen_keys:
                continue
            seen_keys.add(dedupe_key)

            prepared.append(
                {
                    "title": title,
                    "source": source,
                    "url": url,
                    "published_at": (raw.get("publishedAt") or raw.get("published_at") or "").strip(),
                    "description": description,
                    "content": content,
                }
            )

        return prepared

    @staticmethod
    def _format_article_context(article: dict) -> str:
        body = article.get("content") or article.get("description") or ""
        if article.get("description") and article.get("content") and article["description"] not in article["content"]:
            body = f"{article['description']} {article['content']}"
        return (
            f"Title: {article['title']}\n"
            f"Source: {article['source']}\n"
            f"Published: {article.get('published_at') or 'Unknown'}\n"
            f"Summary Input: {body}"
        )

    def _generate_with_fallback(
        self,
        prompt: str,
        system_prompt: str = "",
        max_tokens: int = 500,
    ) -> tuple[str, str]:
        """Try the primary provider first, falling back to secondary provider if needed."""
        primary_name = type(self.provider).__name__
        try:
            text = self.provider.generate(
                prompt=prompt,
                system_prompt=system_prompt,
                max_tokens=max_tokens,
            )
            return text, primary_name
        except Exception as primary_err:
            if self.fallback_provider is None:
                raise
            fallback_name = type(self.fallback_provider).__name__
            print(f"Primary provider ({primary_name}) failed: {primary_err}")
            print(f"Falling back to {fallback_name}...")
            text = self.fallback_provider.generate(
                prompt=prompt,
                system_prompt=system_prompt,
                max_tokens=max_tokens,
            )
            return text, fallback_name

    def _get_cohere_sentiment_provider(self) -> BaseLLMProvider:
        """Resolve Cohere for sentiment analysis, using configured/primary/fallback if needed."""
        if self.sentiment_provider is not None:
            self.sentiment_provider.cost_tracker = self.cost_tracker
            return self.sentiment_provider

        for candidate in (self.fallback_provider, self.provider):
            if candidate is not None and "cohere" in type(candidate).__name__.lower():
                candidate.cost_tracker = self.cost_tracker
                return candidate

        provider = get_llm_provider("cohere")
        provider.cost_tracker = self.cost_tracker
        return provider

    def analyze_sentiment(self, text: str, max_tokens: int = 120) -> str:
        """Analyze sentiment and nuance using Cohere."""
        if not text or not text.strip():
            return "Neutral — No text provided."

        cohere_client = self._get_cohere_sentiment_provider()
        prompt = (
            "Analyze the sentiment and nuance of the following news text. "
            "Respond with one label (Positive, Negative, Neutral, or Mixed) "
            "followed by a concise one-sentence explanation of the tone and nuance:\n\n"
            f"{text.strip()}"
        )
        return cohere_client.generate(
            prompt=prompt,
            system_prompt=self.SENTIMENT_SYSTEM_PROMPT,
            max_tokens=max_tokens,
        )

    def summarize_article(
        self,
        article: dict,
        max_tokens: int = 220,
        include_sentiment: bool = True,
    ) -> dict:
        """Summarize a single normalized article dictionary and optionally analyze sentiment via Cohere."""
        context = self._format_article_context(article)
        prompt = (
            "Summarize this news article in 2-3 concise, factual sentences:\n\n"
            f"{context}"
        )
        summary, provider_used = self._generate_with_fallback(
            prompt=prompt,
            system_prompt=self.SYSTEM_PROMPT,
            max_tokens=max_tokens,
        )

        result = {
            "title": article["title"],
            "source": article["source"],
            "url": article["url"],
            "published_at": article.get("published_at", ""),
            "summary": summary,
            "provider_used": provider_used,
        }
        if include_sentiment:
            result["sentiment"] = self.analyze_sentiment(f"{article['title']}\n{summary}")
        return result

    def summarize_batch(
        self,
        raw_articles: list[dict],
        max_articles: int = 5,
        max_tokens: int = 220,
        include_sentiment: bool = True,
    ) -> list[dict]:
        """Prepare and summarize up to `max_articles` articles."""
        prepared = self.prepare_articles(raw_articles)[:max_articles]
        results: list[dict] = []
        for article in prepared:
            results.append(
                self.summarize_article(
                    article,
                    max_tokens=max_tokens,
                    include_sentiment=include_sentiment,
                )
            )
        return results

    def create_digest(
        self,
        raw_articles: list[dict],
        topic: Optional[str] = None,
        max_articles: int = 5,
        max_tokens: int = 450,
    ) -> str:
        """Create a cohesive news digest across multiple articles."""
        prepared = self.prepare_articles(raw_articles)[:max_articles]
        if not prepared:
            return "No valid articles available to summarize."

        articles_block = "\n\n---\n\n".join(
            self._format_article_context(item) for item in prepared
        )
        focus = f" focused on '{topic}'" if topic else ""
        prompt = (
            f"Create a concise news digest{focus} from the following articles. "
            "Group related points, use brief bullet points with source names, and keep it factual:\n\n"
            f"{articles_block}"
        )
        digest, _ = self._generate_with_fallback(
            prompt=prompt,
            system_prompt=self.SYSTEM_PROMPT,
            max_tokens=max_tokens,
        )
        return digest

    def get_cost_summary(self) -> dict:
        """Return cumulative cost and token metrics for this summarizer."""
        return self.cost_tracker.get_summary()


def build_fallback_provider(primary_name: str) -> Optional[BaseLLMProvider]:
    """Build the opposite provider (OpenAI <-> Cohere) if its API key is available."""
    normalized = (primary_name or "").strip().lower()
    config_cls = __import__("config").Config
    if normalized == "openai" and getattr(config_cls, "COHERE_API_KEY", None):
        return get_llm_provider("cohere")
    if normalized == "cohere" and getattr(config_cls, "OPENAI_API_KEY", None):
        return get_llm_provider("openai")
    return None

