#Automated Scheduling 
# to run in a scheduled runs (for example, every day at 08:00 or every few hours

"""Scheduled runner for periodic news summarization and optional email digest."""
import os
from apscheduler.schedulers.blocking import BlockingScheduler
from bonus_features import ArticleDatabase, send_email_report
from summarizer import NewsSummarizer


def scheduled_job(category: str = "technology", count: int = 3):
    summarizer = NewsSummarizer()
    db = ArticleDatabase()
    articles = summarizer.news_api.fetch_top_headlines(category=category, max_articles=count)
    results = summarizer.process_articles(articles)

    for item in results:
        db.save_article(item, category=category)

    digest_email = os.getenv("REPORT_TO_EMAIL", "").strip()
    if digest_email and results:
        lines = [f"- {r['title']} ({r['source']}): {r['summary']}" for r in results]
        send_email_report(
            subject=f"Daily News Digest ({category})",
            body_text="\n\n".join(lines),
            to_email=digest_email,
        )


if __name__ == "__main__":
    scheduler = BlockingScheduler()
    scheduler.add_job(scheduled_job, "interval", hours=12, kwargs={"category": "technology", "count": 3})
    print("Scheduler started (every 12 hours). Press Ctrl+C to stop.")
    try:
        scheduler.start()
    except (KeyboardInterrupt, SystemExit):
        print("Scheduler stopped.")

