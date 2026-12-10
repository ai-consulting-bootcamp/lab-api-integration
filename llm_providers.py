"""LLM provider integration with fallback support (OpenAI + Cohere)."""
import time

import cohere
from openai import OpenAI

from config import Config

try:  # tiktoken is optional: it is only used to ESTIMATE tokens if the API gives no usage
    import tiktoken
except ImportError:
    tiktoken = None

# Pricing in USD per million tokens. Check the provider pricing pages and update.
# Cohere TRIAL keys are free, so the Cohere model costs $0 here. If you move to a
# production key, put the per-token prices from cohere.com/pricing in this table.
PRICING = {
    "gpt-4o-mini": {"input": 0.15, "output": 0.60},
    "gpt-4o": {"input": 2.50, "output": 10.00},
    "command-a-plus-05-2026": {"input": 0.0, "output": 0.0},
}
DEFAULT_PRICING = {"input": 3.0, "output": 15.0}  # cautious guess for unknown models


class BudgetExceededError(Exception):
    """Raised when the daily budget is used up."""


class CostTracker:
    """Track API costs."""

    def __init__(self):
        self.total_cost = 0.0
        self.requests = []

    def track_request(self, provider, model, input_tokens, output_tokens):
        """Track a single request and return its cost in USD."""
        pricing = PRICING.get(model, DEFAULT_PRICING)
        cost = (input_tokens / 1_000_000) * pricing["input"] + (output_tokens / 1_000_000) * pricing["output"]

        self.total_cost += cost
        self.requests.append({
            "provider": provider,
            "model": model,
            "input_tokens": input_tokens,
            "output_tokens": output_tokens,
            "cost": cost,
        })
        return cost

    def get_summary(self):
        """Get cost summary."""
        total_input = sum(r["input_tokens"] for r in self.requests)
        total_output = sum(r["output_tokens"] for r in self.requests)
        return {
            "total_requests": len(self.requests),
            "total_cost": self.total_cost,
            "total_input_tokens": total_input,
            "total_output_tokens": total_output,
            "average_cost": self.total_cost / max(len(self.requests), 1),
        }

    def check_budget(self, daily_budget):
        """Raise BudgetExceededError if the budget is used up; warn at 90%."""
        if self.total_cost >= daily_budget:
            raise BudgetExceededError(
                f"Daily budget of ${daily_budget:.2f} exceeded! Current: ${self.total_cost:.2f}"
            )

        percent_used = (self.total_cost / daily_budget) * 100
        if percent_used >= 90:
            print(f"⚠️  Warning: {percent_used:.1f}% of daily budget used")


def count_tokens(text, model="gpt-4o-mini"):
    """Estimate tokens in text (tiktoken if available, else 4 characters per token)."""
    text = text or ""
    if tiktoken is not None:
        try:
            return len(tiktoken.encoding_for_model(model).encode(text))
        except Exception:
            pass  # unknown model or no encoding file: use the estimate below
    return len(text) // 4


def _usage_tokens(usage, name, estimate):
    """Use the token count the API reported; fall back to our estimate."""
    value = getattr(usage, name, None)
    return value if isinstance(value, int) else estimate


def _cohere_tokens(response, name, estimate):
    """Read Cohere's token usage (usage.tokens.<name>), or fall back to an estimate."""
    usage = getattr(response, "usage", None)
    for holder in (getattr(usage, "tokens", None), getattr(usage, "billed_units", None)):
        value = getattr(holder, name, None)
        if isinstance(value, (int, float)) and not isinstance(value, bool):
            return int(value)  # Cohere reports token counts as numbers like 12.0
    return estimate


def _cohere_text(response):
    """Join the text parts of a Cohere reply (reasoning models also send 'thinking' parts)."""
    parts = []
    for item in response.message.content:
        text = getattr(item, "text", None)
        if isinstance(text, str):
            parts.append(text)
    return "".join(parts)


class LLMProviders:
    """Manage multiple LLM providers with fallback."""

    def __init__(self):
        # The SDKs retry 429/5xx errors with backoff (max_retries) and stop after the timeout.
        self.openai_client = OpenAI(
            api_key=Config.OPENAI_API_KEY, timeout=Config.REQUEST_TIMEOUT, max_retries=Config.MAX_RETRIES
        )
        self.cohere_client = cohere.ClientV2(
            api_key=Config.COHERE_API_KEY, timeout=Config.REQUEST_TIMEOUT, max_retries=Config.MAX_RETRIES
        )
        self.cost_tracker = CostTracker()

        # Our own limiter keeps us under the requests-per-minute limits
        self.openai_last_call = 0
        self.cohere_last_call = 0
        self.openai_interval = 60.0 / Config.OPENAI_RPM
        self.cohere_interval = 60.0 / Config.COHERE_RPM

    def _wait_openai(self):
        """Rate limit OpenAI calls."""
        elapsed = time.time() - self.openai_last_call
        if elapsed < self.openai_interval:
            time.sleep(self.openai_interval - elapsed)
        self.openai_last_call = time.time()

    def _wait_cohere(self):
        """Rate limit Cohere calls."""
        elapsed = time.time() - self.cohere_last_call
        if elapsed < self.cohere_interval:
            time.sleep(self.cohere_interval - elapsed)
        self.cohere_last_call = time.time()

    def ask_openai(self, prompt, model=None):
        """Ask OpenAI and track the cost."""
        model = model or Config.OPENAI_MODEL
        self._wait_openai()

        response = self.openai_client.chat.completions.create(
            model=model,
            messages=[{"role": "user", "content": prompt}],
        )
        output_text = response.choices[0].message.content or ""

        usage = getattr(response, "usage", None)
        input_tokens = _usage_tokens(usage, "prompt_tokens", count_tokens(prompt, model))
        output_tokens = _usage_tokens(usage, "completion_tokens", count_tokens(output_text, model))

        self.cost_tracker.track_request("openai", model, input_tokens, output_tokens)
        self.cost_tracker.check_budget(Config.DAILY_BUDGET)
        return output_text

    def ask_cohere(self, prompt, model=None):
        """Ask Cohere and track the cost."""
        model = model or Config.COHERE_MODEL
        self._wait_cohere()

        response = self.cohere_client.chat(
            model=model,
            messages=[{"role": "user", "content": prompt}],
        )
        output_text = _cohere_text(response)

        input_tokens = _cohere_tokens(response, "input_tokens", count_tokens(prompt))
        output_tokens = _cohere_tokens(response, "output_tokens", count_tokens(output_text))

        self.cost_tracker.track_request("cohere", model, input_tokens, output_tokens)
        self.cost_tracker.check_budget(Config.DAILY_BUDGET)
        return output_text

    def ask_with_fallback(self, prompt, primary="openai"):
        """Ask the primary provider; if it fails, ask the other one.

        Returns {"provider": ..., "response": ...}.
        Raises RuntimeError("All providers failed") if both fail.
        """
        order = ["openai", "cohere"] if primary == "openai" else ["cohere", "openai"]
        ask = {"openai": self.ask_openai, "cohere": self.ask_cohere}

        try:
            print(f"Trying {order[0]} (primary)...")
            return {"provider": order[0], "response": ask[order[0]](prompt)}
        except Exception as e:
            print(f"✗ Primary provider failed: {e}")
            print("Falling back to secondary provider...")

        try:
            return {"provider": order[1], "response": ask[order[1]](prompt)}
        except Exception as e2:
            print(f"✗ Secondary provider also failed: {e2}")
            raise RuntimeError("All providers failed") from e2


# Test the module (Checkpoint 3)
if __name__ == "__main__":
    Config.validate()
    providers = LLMProviders()

    print("Testing OpenAI:")
    print(f"Response: {providers.ask_openai('What is Python? Answer in one sentence.')}\n")

    print("Testing Cohere:")
    print(f"Response: {providers.ask_cohere('What is Python? Answer in one sentence.')}\n")

    print("Testing fallback:")
    result = providers.ask_with_fallback("What is machine learning? Answer in one sentence.")
    print(f"Provider used: {result['provider']}")
    print(f"Response: {result['response']}\n")

    summary = providers.cost_tracker.get_summary()
    print(f"Total cost: ${summary['total_cost']:.4f}")
    print(f"Total requests: {summary['total_requests']}")