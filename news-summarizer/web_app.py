"""Web interface for the news summarizer (extra).

Run from the news-summarizer/ folder, using the project's .venv:
    ../.venv/bin/uvicorn web_app:app --reload
Then open http://127.0.0.1:8000  (interactive API docs at /docs)
"""
import asyncio

from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse
from pydantic import BaseModel, Field

from config import Config
from summarizer import AsyncNewsSummarizer

app = FastAPI(title="News Summarizer")

# One shared summarizer for the whole app, so the CostTracker total and the
# rate-limit timers carry across requests. AsyncNewsSummarizer inherits the
# sync methods too, so it covers both modes.
summarizer = AsyncNewsSummarizer()

CATEGORIES = ["technology", "business", "health", "general"]


class SummarizeRequest(BaseModel):
    category: str = "technology"
    num_articles: int = Field(3, ge=1, le=10)  # FastAPI rejects anything outside 1-10
    use_async: bool = False


@app.get("/", response_class=HTMLResponse)
def index():
    """Serve the single-page form."""
    options = "".join(f'<option value="{c}">{c.title()}</option>' for c in CATEGORIES)
    return HTML_PAGE.replace("{{OPTIONS}}", options)


@app.post("/summarize")
async def summarize(req: SummarizeRequest):
    """Fetch articles, summarize + analyze sentiment, return JSON."""
    if req.category not in CATEGORIES:
        raise HTTPException(status_code=400, detail=f"category must be one of {CATEGORIES}")

    # Budget guard: stop before spending more once the daily budget is used up.
    try:
        summarizer.llm_providers.cost_tracker.check_budget(Config.DAILY_BUDGET)
    except Exception as e:
        raise HTTPException(status_code=402, detail=str(e))

    # fetch_top_headlines uses blocking requests.get(), so run it in a thread
    articles = await asyncio.to_thread(
        summarizer.news_api.fetch_top_headlines,
        category=req.category,
        max_articles=req.num_articles,
    )
    if not articles:
        raise HTTPException(status_code=502, detail="No articles fetched. Check NEWS_API_KEY.")

    if req.use_async:
        results = await summarizer.process_articles_async(articles, max_concurrent=3)
        # gather(return_exceptions=True) can leave Exception objects in the
        # list; turn them into plain dicts so the response always serializes.
        results = [{"error": str(r)} if isinstance(r, Exception) else r for r in results]
    else:
        # Blocking LLM calls: keep them off the event loop
        results = await asyncio.to_thread(summarizer.process_articles, articles)

    return {
        "category": req.category,
        "results": results,
        "cost": summarizer.llm_providers.cost_tracker.get_summary(),
    }


# Single page: a form plus a fetch() call. No templates or build step.
HTML_PAGE = """<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>The Daily Digest · News Summarizer</title>
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
  <link href="https://fonts.googleapis.com/css2?family=Fraunces:opsz,wght@9..144,500;9..144,700&family=Inter:wght@400;500;600&display=swap" rel="stylesheet">
  <style>
    :root {
      --bg: #0f1117;
      --panel: #171a23;
      --card: #1c2030;
      --line: #2a2f42;
      --text: #e8e9ef;
      --muted: #9097ad;
      --accent: #f5b14c;
      --accent-2: #ff7a59;
      --pos: #3ecf8e;
      --neg: #ff6b6b;
      --neu: #8ea0c4;
      --mix: #c79bff;
      --radius: 14px;
    }
    * { box-sizing: border-box; }
    body {
      margin: 0;
      font-family: "Inter", system-ui, sans-serif;
      color: var(--text);
      background:
        radial-gradient(1200px 500px at 10% -10%, rgba(245,177,76,0.12), transparent 60%),
        radial-gradient(900px 500px at 110% 10%, rgba(255,122,89,0.10), transparent 60%),
        var(--bg);
      min-height: 100vh;
      line-height: 1.55;
    }
    .wrap { max-width: 880px; margin: 0 auto; padding: 3rem 1.25rem 4rem; }

    header { text-align: center; margin-bottom: 2.25rem; }
    .kicker {
      display: inline-block; font-size: 0.75rem; letter-spacing: 0.18em; text-transform: uppercase;
      color: var(--accent); border: 1px solid rgba(245,177,76,0.35); border-radius: 999px;
      padding: 0.3rem 0.8rem; margin-bottom: 1rem;
    }
    h1 {
      font-family: "Fraunces", Georgia, serif; font-weight: 700;
      font-size: clamp(2.2rem, 6vw, 3.4rem); line-height: 1.05; margin: 0 0 0.6rem;
      background: linear-gradient(90deg, #fff 0%, var(--accent) 60%, var(--accent-2) 100%);
      -webkit-background-clip: text; background-clip: text; color: transparent;
    }
    .tagline { color: var(--muted); margin: 0; }

    form {
      display: flex; flex-wrap: wrap; gap: 1rem; align-items: flex-end;
      background: var(--panel); border: 1px solid var(--line); border-radius: var(--radius);
      padding: 1.25rem; box-shadow: 0 10px 40px rgba(0,0,0,0.35);
    }
    .field { display: flex; flex-direction: column; gap: 0.35rem; }
    .field span { font-size: 0.75rem; text-transform: uppercase; letter-spacing: 0.08em; color: var(--muted); }
    select, input[type=number] {
      background: var(--bg); color: var(--text); border: 1px solid var(--line); border-radius: 10px;
      padding: 0.6rem 0.75rem; font: inherit; min-width: 9rem;
    }
    input[type=number] { min-width: 5.5rem; width: 5.5rem; }
    select:focus, input:focus { outline: 2px solid var(--accent); outline-offset: 1px; }

    .toggle { display: flex; align-items: center; gap: 0.55rem; cursor: pointer; padding-bottom: 0.55rem; user-select: none; }
    .toggle input { display: none; }
    .switch { width: 40px; height: 22px; border-radius: 999px; background: var(--line); position: relative; transition: background .2s; }
    .switch::after {
      content: ""; position: absolute; top: 3px; left: 3px; width: 16px; height: 16px;
      border-radius: 50%; background: #fff; transition: transform .2s;
    }
    .toggle input:checked + .switch { background: var(--accent); }
    .toggle input:checked + .switch::after { transform: translateX(18px); }

    button {
      margin-left: auto; border: 0; border-radius: 10px; padding: 0.7rem 1.4rem;
      font: 600 1rem "Inter", sans-serif; color: #1a1205; cursor: pointer;
      background: linear-gradient(135deg, var(--accent), var(--accent-2));
      box-shadow: 0 6px 20px rgba(255,122,89,0.35); transition: transform .15s, box-shadow .15s, opacity .15s;
    }
    button:hover { transform: translateY(-1px); box-shadow: 0 10px 26px rgba(255,122,89,0.45); }
    button:disabled { opacity: 0.55; cursor: wait; transform: none; }

    #status { min-height: 1.5rem; margin: 1.25rem 0 0.25rem; color: var(--muted); font-size: 0.92rem; display: flex; align-items: center; gap: 0.6rem; flex-wrap: wrap; }
    #status.error { color: var(--neg); }
    .pill { background: var(--panel); border: 1px solid var(--line); border-radius: 999px; padding: 0.2rem 0.7rem; font-size: 0.82rem; color: var(--text); }
    .spinner { width: 16px; height: 16px; border: 2px solid var(--line); border-top-color: var(--accent); border-radius: 50%; animation: spin .8s linear infinite; }
    @keyframes spin { to { transform: rotate(360deg); } }

    .card {
      background: var(--card); border: 1px solid var(--line); border-radius: var(--radius);
      padding: 1.4rem 1.5rem; margin: 1rem 0; position: relative; overflow: hidden;
      animation: rise .45s ease both;
    }
    .card::before { content: ""; position: absolute; inset: 0 auto 0 0; width: 4px; background: var(--tone, var(--neu)); }
    @keyframes rise { from { opacity: 0; transform: translateY(10px); } to { opacity: 1; transform: none; } }
    .meta { display: flex; justify-content: space-between; align-items: center; gap: 1rem; font-size: 0.8rem; color: var(--muted); margin-bottom: 0.5rem; }
    .source { text-transform: uppercase; letter-spacing: 0.08em; color: var(--accent); font-weight: 600; }
    .card h2 { font-family: "Fraunces", Georgia, serif; font-weight: 500; font-size: 1.35rem; line-height: 1.3; margin: 0 0 0.75rem; }
    .card h2 a { color: var(--text); text-decoration: none; background-image: linear-gradient(var(--accent), var(--accent)); background-size: 0 1px; background-repeat: no-repeat; background-position: 0 100%; transition: background-size .25s; }
    .card h2 a:hover { background-size: 100% 1px; }
    .summary { margin: 0 0 1rem; color: #d3d6e2; }
    .badge {
      display: inline-flex; align-items: center; gap: 0.4rem; font-size: 0.78rem; font-weight: 600;
      padding: 0.25rem 0.7rem; border-radius: 999px; color: var(--tone); background: color-mix(in srgb, var(--tone) 14%, transparent);
      border: 1px solid color-mix(in srgb, var(--tone) 40%, transparent);
    }
    .badge .dot { width: 7px; height: 7px; border-radius: 50%; background: var(--tone); }
    details { margin-top: 0.75rem; }
    summary { cursor: pointer; color: var(--muted); font-size: 0.85rem; }
    summary:hover { color: var(--text); }
    .analysis { white-space: pre-line; font-size: 0.9rem; color: #c3c7d6; margin-top: 0.6rem; padding: 0.85rem 1rem; background: var(--bg); border-radius: 10px; border: 1px solid var(--line); }
    .card.failed { --tone: var(--neg); }
    .card.failed p { color: var(--neg); margin: 0; }

    .skeleton { height: 150px; background: linear-gradient(90deg, var(--card) 0%, #232840 50%, var(--card) 100%); background-size: 200% 100%; animation: shimmer 1.4s infinite; border: 1px solid var(--line); border-radius: var(--radius); margin: 1rem 0; }
    @keyframes shimmer { from { background-position: 200% 0; } to { background-position: -200% 0; } }

    footer { text-align: center; color: var(--muted); font-size: 0.8rem; margin-top: 3rem; }
    @media (max-width: 560px) { button { margin-left: 0; width: 100%; } }
  </style>
</head>
<body>
  <div class="wrap">
    <header>
      <span class="kicker">AI-powered briefing</span>
      <h1>The Daily Digest</h1>
      <p class="tagline">Top headlines, summarized by OpenAI and read for mood by Claude.</p>
    </header>

    <form id="form">
      <label class="field"><span>Category</span><select name="category">{{OPTIONS}}</select></label>
      <label class="field"><span>Articles</span><input type="number" name="num_articles" min="1" max="10" value="3"></label>
      <label class="toggle"><input type="checkbox" name="use_async"><span class="switch"></span>Async mode</label>
      <button type="submit" id="go">Summarize ✦</button>
    </form>

    <div id="status"></div>
    <div id="results"></div>

    <footer>Built with FastAPI · OpenAI · Anthropic · NewsAPI</footer>
  </div>

  <script>
    const form = document.getElementById("form");
    const statusEl = document.getElementById("status");
    const out = document.getElementById("results");
    const btn = document.getElementById("go");

    const TONES = { positive: "var(--pos)", negative: "var(--neg)", neutral: "var(--neu)", mixed: "var(--mix)" };

    // Small helper: create an element and set its text safely (textContent, never innerHTML).
    function el(tag, className, text) {
      const node = document.createElement(tag);
      if (className) node.className = className;
      if (text != null) node.textContent = text;
      return node;
    }

    // The sentiment text looks like "**Overall sentiment:** Mildly positive ...";
    // take the first label word on that line.
    function sentimentLabel(text) {
      const m = /overall sentiment[^\\n]*?(positive|negative|neutral|mixed)/i.exec(text || "");
      return m ? m[1].toLowerCase() : "neutral";
    }

    function formatDate(iso) {
      const d = new Date(iso);
      return isNaN(d) ? "" : d.toLocaleString(undefined, { dateStyle: "medium", timeStyle: "short" });
    }

    function safeUrl(url) {
      try { const u = new URL(url); return /^https?:$/.test(u.protocol) ? u.href : null; } catch { return null; }
    }

    function renderCard(item, i) {
      const card = el("article", "card");
      card.style.animationDelay = (i * 80) + "ms";

      if (item.error) {
        card.classList.add("failed");
        card.append(el("p", null, "This article could not be processed: " + item.error));
        return card;
      }

      const label = sentimentLabel(item.sentiment);
      card.style.setProperty("--tone", TONES[label]);

      const meta = el("div", "meta");
      meta.append(el("span", "source", item.source || "Unknown source"), el("span", null, formatDate(item.published_at)));

      const h2 = el("h2");
      const href = safeUrl(item.url);
      if (href) {
        const a = el("a", null, item.title);
        a.href = href; a.target = "_blank"; a.rel = "noopener noreferrer";
        h2.append(a);
      } else {
        h2.textContent = item.title;
      }

      const badge = el("span", "badge");
      badge.append(el("span", "dot"), document.createTextNode(label[0].toUpperCase() + label.slice(1)));

      const details = el("details");
      details.append(el("summary", null, "Sentiment analysis"), el("div", "analysis", (item.sentiment || "").replace(/\\*\\*/g, "")));

      card.append(meta, h2, el("p", "summary", item.summary), badge, details);
      return card;
    }

    form.addEventListener("submit", async (e) => {
      e.preventDefault();
      const f = new FormData(form);
      const n = Number(f.get("num_articles")) || 3;

      btn.disabled = true;
      statusEl.className = "";
      statusEl.replaceChildren(el("span", "spinner"), el("span", null, "Reading the news and asking the models…"));
      out.replaceChildren(...Array.from({ length: Math.min(n, 4) }, () => el("div", "skeleton")));

      try {
        const res = await fetch("/summarize", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            category: f.get("category"),
            num_articles: n,
            use_async: f.get("use_async") === "on",
          }),
        });
        const data = await res.json();

        if (!res.ok) {
          const msg = typeof data.detail === "string" ? data.detail : JSON.stringify(data.detail);
          statusEl.className = "error";
          statusEl.replaceChildren(el("span", null, "⚠ " + msg));
          out.replaceChildren();
          return;
        }

        out.replaceChildren(...data.results.map(renderCard));
        if (!data.results.length) out.append(el("p", "tagline", "No articles could be processed this time."));

        const c = data.cost;
        statusEl.replaceChildren(
          el("span", null, `${data.results.length} stories`),
          el("span", "pill", `${c.total_requests} API calls`),
          el("span", "pill", `$${c.total_cost.toFixed(4)} spent this session`)
        );
      } catch (err) {
        statusEl.className = "error";
        statusEl.replaceChildren(el("span", null, "⚠ Could not reach the server: " + err.message));
        out.replaceChildren();
      } finally {
        btn.disabled = false;
      }
    });
  </script>
</body>
</html>"""
