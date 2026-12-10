# Sentiment consistency across runs (limitation)

The same articles were analyzed by Claude Haiku 5.5 in several runs on 2026-12-10.
Same input article, different confidence and wording each time.

| Article | Run 1 (summarizer.py) | Run 2 (summarizer.py) | Run 3 (async test) | Run 4 (main.py, async) |
|---|---|---|---|---|
| GTA 6 talk (Kotaku) | Neutral, 85% | Neutral, leaning slightly negative, 75% | Neutral, 85% | Neutral, leaning slightly negative, 80% |
| ASP.NET flaw (The Hacker News) | Negative, 85% | Negative, 85% | Negative, 90% | Negative (leaning concerned), 80% |

The label stayed stable. The confidence moved by up to 10 points, and the format
changed between runs (some answers used **bold**, line breaks varied).

Note: the summary also changes each run (OpenAI rewrites it), so the sentiment model
does not receive exactly the same text every time. Part of the variation comes from there.

Fix for a real client: temperature=0 on both calls, and a strict output format
(for example JSON with `sentiment` limited to positive/negative/neutral and a
numeric `confidence`), so results can be stored and compared over time.
