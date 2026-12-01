#adding Response Caching to avoid re-processing identical articles: SHA-256 keyed JSON/SQLite cache (ResponseCache) so identical articles/prompts are not re-sent to LLMs.
#Storing processed articles in SQLite database: ArticleDatabase storing processed articles, summaries, sentiment, and timestamps in news_cache.db.
#Multi-Provider Registry: ProviderRegistry wrapping OpenAI and Google Gemini with fallback support.
#Trending Topics Analytics: extract_trending_topics(...) using token/keyword frequency across titles and summaries.

"""Bonus features: response caching, SQLite storage, provider registry, analytics, scheduling, and email."""
from collections import Counter
from datetime import datetime, timezone
from email.message import EmailMessage
import hashlib
import json
import os
import re
import smtplib
import sqlite3
from typing import Any

from llm_providers import LLMProviders


STOPWORDS = {
    "the", "and", "for", "with", "from", "that", "this", "have", "has", "are",
    "was", "were", "will", "your", "you", "about", "into", "over", "after",
    "more", "than", "new", "top", "best", "deals", "news", "says", "said",
}


class ResponseCache:
    """SQLite-backed cache for LLM responses keyed by prompt + model + task."""

    def __init__(self, db_path: str = "news_cache.db"):
        self.db_path = db_path
        self._init_db()

    def _connect(self) -> sqlite3.Connection:
        return sqlite3.connect(self.db_path)

    def _init_db(self) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS llm_cache (
                    cache_key TEXT PRIMARY KEY,
                    provider TEXT NOT NULL,
                    model TEXT NOT NULL,
                    response_text TEXT NOT NULL,
                    created_at TEXT NOT NULL
                )
                """
            )
            conn.commit()

    @staticmethod
    def make_key(task: str, provider: str, prompt: str) -> str:
        payload = f"{task}|{provider}|{prompt}".encode("utf-8")
        return hashlib.sha256(payload).hexdigest()

    def get(self, cache_key: str) -> str | None:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT response_text FROM llm_cache WHERE cache_key = ?",
                (cache_key,),
            ).fetchone()
        return row[0] if row else None

    def set(self, cache_key: str, provider: str, model: str, response_text: str) -> None:
        now = datetime.now(timezone.utc).isoformat()
        with self._connect() as conn:
            conn.execute(
                """
                INSERT OR REPLACE INTO llm_cache (cache_key, provider, model, response_text, created_at)
                VALUES (?, ?, ?, ?, ?)
                """,
                (cache_key, provider, model, response_text, now),
            )
            conn.commit()


class ArticleDatabase:
    """Stores processed news articles and analysis in SQLite."""

    def __init__(self, db_path: str = "news_cache.db"):
        self.db_path = db_path
        self._init_db()

    def _connect(self) -> sqlite3.Connection:
        return sqlite3.connect(self.db_path)

    def _init_db(self) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS processed_articles (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    url TEXT UNIQUE,
                    title TEXT NOT NULL,
                    source TEXT,
                    category TEXT,
                    summary TEXT,
                    sentiment TEXT,
                    published_at TEXT,
                    processed_at TEXT NOT NULL
                )
                """
            )
            conn.commit()

    def save_article(self, article: dict[str, Any], category: str = "general") -> None:
        now = datetime.now(timezone.utc).isoformat()
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO processed_articles
                    (url, title, source, category, summary, sentiment, published_at, processed_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(url) DO UPDATE SET
                    title = excluded.title,
                    source = excluded.source,
                    category = excluded.category,
                    summary = excluded.summary,
                    sentiment = excluded.sentiment,
                    published_at = excluded.published_at,
                    processed_at = excluded.processed_at
                """,
                (
                    article.get("url", ""),
                    article.get("title", ""),
                    article.get("source", "Unknown"),
                    category,
                    article.get("summary", ""),
                    article.get("sentiment", ""),
                    article.get("published_at", ""),
                    now,
                ),
            )
            conn.commit()

    def recent_articles(self, limit: int = 20) -> list[dict[str, Any]]:
        with self._connect() as conn:
            conn.row_factory = sqlite3.Row
            rows = conn.execute(
                """
                SELECT id, url, title, source, category, summary, sentiment, published_at, processed_at
                FROM processed_articles
                ORDER BY id DESC
                LIMIT ?
                """,
                (limit,),
            ).fetchall()
        return [dict(r) for r in rows]


class ProviderRegistry:
    """Named multi-provider router (OpenAI + Google Gemini + fallback)."""

    def __init__(self, llm_providers: LLMProviders | None = None, cache: ResponseCache | None = None):
        self.llm = llm_providers or LLMProviders()
        self.cache = cache or ResponseCache()

    def ask(self, prompt: str, provider: str = "openai", task: str = "general", use_cache: bool = True) -> dict[str, str]:
        cache_key = self.cache.make_key(task, provider, prompt)
        if use_cache:
            cached = self.cache.get(cache_key)
            if cached is not None:
                return {"provider": f"{provider} (cached)", "response": cached}

        if provider == "gemini":
            text = self.llm.ask_gemini(prompt)
            model_name = getattr(self.llm, "google_model", "gemini")
        else:
            text = self.llm.ask_openai(prompt)
            model_name = getattr(self.llm, "openai_model", "gpt-4o-mini")

        if use_cache and text:
            self.cache.set(cache_key, provider, str(model_name), text)
        return {"provider": provider, "response": text}


def extract_trending_topics(articles: list[dict[str, Any]], top_n: int = 8) -> list[tuple[str, int]]:
    """Calculate top recurring topic keywords across article titles and summaries."""
    counts: Counter[str] = Counter()
    for item in articles:
        combined = f"{item.get('title', '')} {item.get('summary', '')}".lower()
        tokens = re.findall(r"[a-z0-9]{3,}", combined)
        filtered = {tok for tok in tokens if tok not in STOPWORDS and not tok.isdigit()}
        counts.update(filtered)
    return counts.most_common(top_n)


def send_email_report(
    subject: str,
    body_text: str,
    to_email: str,
    smtp_host: str | None = None,
    smtp_port: int | None = None,
    smtp_user: str | None = None,
    smtp_password: str | None = None,
) -> None:
    """Send a plain-text daily digest email via SMTP (configured through .env)."""
    host = smtp_host or os.getenv("SMTP_HOST", "")
    port = smtp_port or int(os.getenv("SMTP_PORT", "587"))
    user = smtp_user or os.getenv("SMTP_USER", "")
    password = smtp_password or os.getenv("SMTP_PASSWORD", "")

    if not host or not user or not password or not to_email:
        raise ValueError("Missing SMTP_HOST, SMTP_USER, SMTP_PASSWORD, or recipient email.")

    msg = EmailMessage()
    msg["Subject"] = subject
    msg["From"] = user
    msg["To"] = to_email
    msg.set_content(body_text)

    with smtplib.SMTP(host, port, timeout=20) as server:
        server.starttls()
        server.login(user, password)
        server.send_message(msg)