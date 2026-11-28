# Lab API Integration | Multi-Provider News Summarizer | The Daily Digest Project
## Challenges

Most of the challenges came from the environment, not the code. Imports such as `fastapi` and `summarizer` could not be resolved because packages were missing from the project's virtual environment, conda's `base` environment was active instead of `.venv`, and the notebook lived in a different folder from the source files. 

Uvicorn also failed when started from the wrong directory or when an old server was still using the port. I solved these by installing the requirements into `.venv`, pointing VS Code and Jupyter at the `news-summarizer` folder, and always starting the server from that folder. Two code issues came up as well. `asyncio.run()` fails inside Jupyter, where an event loop is already running, so `main.py` falls back to running the coroutine in a separate thread. 

Some NewsAPI articles, such as Google News items, have no description or content, which made the summarizer crash and silently drop them; it now uses an empty string instead. Finally, I finished the web interface: it has a daily budget check, turns failed articles into error cards, and shows each story as a card with a sentiment badge.

## Other Challenges/Ideas
- Schedule a daily digest that is sent by email or chat apps;
- Add more providers;
- Cost estimation before each run;
- Create a dartabse to store processed articles in SQLite database.

## What I learned
Understand how to integrate multiple providers and how to make them reliable, affordable and trustworthy.

Considering a real-life project, what stayed with me for the future:

- **Plan for failure from the start**. APIs time out, hit rate limits and go down. The fallback provider and retries are why this pipeline doesn't break the first time an API misbehaves. For clients, also avoid depending on a single AI vendor.

- **Control costs from the first day**. Clients will ask what it costs per month before they ask how clever it is. Tracking tokens and cost per request, plus a hard daily budget, turns that into a number you can show them.

- **Never fail silently**. Real data is messy: some articles had no text. So, make failures visible, like the error cards, and log them.

- **Concurrency is about speed and limits together**. Async processing is what makes hundreds of articles a day possible. The semaphore keeps you under the providers' rate limits. Scaling up without a limit like that just produces more errors faster.

- **The setup is part of what you deliver**. A client's team has to be able to run your work, so pinned requirements, a .env.example, clear run instructions and tests are part of the product.