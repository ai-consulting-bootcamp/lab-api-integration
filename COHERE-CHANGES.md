# Lab "Two brains, zero single point of failure": Anthropic → Cohere

**What changes:** OpenAI still writes the summary. **Cohere replaces Anthropic** for the sentiment analysis and as the backup (fallback) provider. Everything else stays the same.

Tested with the `cohere` Python SDK 7.3.2 (December 2026). Use `cohere>=5.15.0`: older versions (5.0 to 5.7) don't have `ClientV2`.

---

## Before you start: what you need

1. A free Cohere **trial key**: https://dashboard.cohere.com/api-keys (sign up and copy the key).
2. The trial key is free but limited: **20 chat calls per minute** and **1,000 calls per month**. That is plenty for this lab.
3. Your **OpenAI key** (you already have it).
4. A free **NewsAPI key**: sign up at https://newsapi.org/register. The key is shown right after you sign up.

---

## Changes, file by file (simple English)

### 1. `requirements.txt`
- Replace `anthropic>=0.18.0` with `cohere>=5.15.0`.
- **Why:** we install the Cohere library instead of the Anthropic one.

### 2. `.env` (and `.env.example`)
- Replace `ANTHROPIC_API_KEY=...` with `COHERE_API_KEY=...`.
- **Why:** the app reads the Cohere key from this variable.

### 3. `config.py`
| Before | After | Why |
|---|---|---|
| `ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY")` | `COHERE_API_KEY = os.getenv("COHERE_API_KEY")` | New key name |
| `ANTHROPIC_MODEL = "claude-3-5-sonnet-20241022"` | `COHERE_MODEL = "command-a-03-2025"` | Command A is Cohere's main chat model |
| `ANTHROPIC_RPM = 50` | `COHERE_RPM = 20` | The free trial key allows only 20 chat calls per minute |
| `("ANTHROPIC_API_KEY", ...)` in `validate()` | `("COHERE_API_KEY", ...)` | Check the right key is present |

### 4. `llm_providers.py` (the main change)
| Before (Anthropic) | After (Cohere) | Why |
|---|---|---|
| `from anthropic import Anthropic` | `import cohere` | New library |
| `Anthropic(api_key=...)` | `cohere.ClientV2(api_key=Config.COHERE_API_KEY)` | `ClientV2` is the current Cohere client. Do **not** use the old `cohere.Client` (v1). |
| `self.anthropic_client.messages.create(model=..., max_tokens=1024, messages=[...])` | `self.cohere_client.chat(model=..., max_tokens=1024, messages=[...])` | Cohere's method is `.chat()`. The `messages` list looks the same: `{"role": "user", "content": prompt}` |
| `output_text = response.content[0].text` | `output_text = "".join(part.text for part in response.message.content if part.type == "text")` | Cohere puts the answer inside `.message.content`. We keep only the `text` parts, because newer models (`command-a-plus`, `command-a-reasoning`) can also send `thinking` parts first |
| `ask_anthropic()`, `_wait_anthropic()`, `anthropic_last_call`, `anthropic_interval` | `ask_cohere()`, `_wait_cohere()`, `cohere_last_call`, `cohere_interval` | Rename so the code says what it does |
| Pricing: `"claude-3-5-sonnet-20241022": {3.00, 15.00}` | `"command-a-03-2025": {2.50, 10.00}` | Cohere price per 1M tokens (production key) |
| `track_request("anthropic", ...)` | `track_request("cohere", ...)` | Cost report shows the right provider |
| Fallback returns `"provider": "anthropic"` | returns `"provider": "cohere"` | Same fallback logic, new name |

### 5. `summarizer.py`
- `ask_anthropic(...)` → `ask_cohere(...)` in two places: the summary fallback and the sentiment step.
- Print messages now say "Cohere" instead of "Anthropic".
- **Logic is the same:** OpenAI summarizes → Cohere analyzes sentiment. If OpenAI fails, Cohere does both.

### 6. `test_summarizer.py`
- `test_get_summary`: uses `"cohere", "command-a-03-2025"` instead of the Claude model.
- `test_summarize_article`: patches `ask_cohere` instead of `ask_anthropic`.
- **New** `test_ask_cohere`: fake Cohere client with a `thinking` part and a `text` part, checks we return only the text.
- **New** `test_fallback_to_cohere`: OpenAI fails → Cohere answers.

### 7. `news_api.py`, `main.py`: no changes.

---

## Common errors and quick fixes

| Error | Cause | Fix |
|---|---|---|
| `ModuleNotFoundError: No module named 'cohere'` | Libraries not reinstalled | `pip install -r requirements.txt` |
| `Missing required configuration: COHERE_API_KEY` | `.env` still says `ANTHROPIC_API_KEY` | Rename the variable in `.env` |
| `AttributeError: ... has no attribute 'content'` | Used Anthropic shape `response.content[0].text` | Read the text parts of `response.message.content` |
| Empty or `None` answer | Used `content[0].text` with a thinking model | Keep only parts where `part.type == "text"` |
| `TypeError` about `message=` / `chat_history` | Used the old v1 `cohere.Client()` | Use `cohere.ClientV2()` and a `messages=[...]` list |
| `404 model not found` | Old model name like `command` or `command-r` (retired Sept 2025) | Use `command-a-03-2025` |
| `429 TooManyRequestsError` | Trial key: max 20 calls/min | Keep `COHERE_RPM = 20`, or process fewer articles |
| Cost shows money but the key is free | Tracker uses production prices | Normal: it shows what the run would cost in production |
