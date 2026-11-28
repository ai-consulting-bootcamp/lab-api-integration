# creating a simple Web UI with FastAPI web interface.
#Creating a web_app.py to serve a clean HTML dashboard, trigger summarization for a category/count, persist results to SQLite, and show trending topics:

"""FastAPI web interface for the News Summarizer."""
from fastapi import FastAPI, Query
from fastapi.responses import HTMLResponse
from bonus_features import ArticleDatabase, extract_trending_topics
from summarizer import NewsSummarizer

app = FastAPI(title="News Summarizer Dashboard")
db = ArticleDatabase()


@app.get("/", response_class=HTMLResponse)
def home(category: str = Query(default="technology"), limit: int = Query(default=10, ge=1, le=50)):
    articles = db.recent_articles(limit=limit)
    topics = extract_trending_topics(articles, top_n=8)
    topic_badges = "".join(
        f"<span style='background:#eef2ff;padding:4px 10px;border-radius:12px;margin-right:6px;'>{word} ({cnt})</span>"
        for word, cnt in topics
    ) or "<em>No articles stored yet.</em>"

    cards = "".join(
        f"""
        <div style='border:1px solid #ddd;border-radius:8px;padding:14px;margin-bottom:12px;'>
          <h3 style='margin:0 0 6px 0;'><a href='{a.get("url", "#")}' target='_blank'>{a.get("title", "")}</a></h3>
          <small>Source: {a.get("source", "")} | Category: {a.get("category", "")}</small>
          <p><strong>Summary:</strong> {a.get("summary", "")}</p>
          <p><strong>Sentiment:</strong> {a.get("sentiment", "")}</p>
        </div>
        """
        for a in articles
    ) or "<p>Run <code>POST /api/run?category=technology&amp;count=3</code> or use <code>main.py</code> to populate articles.</p>"

    return f"""
    <html>
      <head><title>News Summarizer</title></head>
      <body style='font-family:sans-serif;max-width:860px;margin:32px auto;padding:0 16px;'>
        <h1>News Summarizer &amp; Sentiment Dashboard</h1>
        <p><strong>Trending Topics:</strong> {topic_badges}</p>
        <hr/>
        {cards}
      </body>
    </html>
    """


@app.post("/api/run")
def run_summarizer(category: str = "technology", count: int = 3):
    summarizer = NewsSummarizer()
    raw_articles = summarizer.news_api.fetch_top_headlines(category=category, max_articles=count)
    results = summarizer.process_articles(raw_articles)
    for item in results:
        db.save_article(item, category=category)
    return {
        "processed_count": len(results),
        "trending_topics": extract_trending_topics(results, top_n=8),
        "cost_summary": summarizer.llm_providers.cost_tracker.get_summary(),
        "articles": results,
    }