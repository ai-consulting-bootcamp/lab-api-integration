"""LLM provider integration with cost tracking, rate limiting and fallback.

Providers used in this lab:
- OpenAI (gpt-4o-mini) -> summaries (fast and cheap)
- Cohere (Command A)   -> sentiment analysis (replaces Anthropic Claude, free trial key)
"""
import threading
import time

import cohere
from openai import OpenAI

from config import Config

# ----------------------------------------------------------------------
# Prices in USD per 1 MILLION tokens (official list prices)
# Our Cohere TRIAL key is free - we still use the production price,
# so the cost report shows what this pipeline would really cost.
# ----------------------------------------------------------------------
PRICING = {
    "gpt-4o-mini": {"input": 0.15, "output": 0.60},
    "gpt-4o": {"input": 2.50, "output": 10.00},
    "command-a-03-2025": {"input": 2.50, "output": 10.00},
    "command-r7b-12-2024": {"input": 0.0375, "output": 0.15},
}
# Unknown model? Assume an expensive price, so we never UNDER-estimate costs.
DEFAULT_PRICING = {"input": 3.00, "output": 15.00}


class BudgetExceededError(Exception):
    """Raised when the daily budget is used up.

    It is a separate error type on purpose: running out of budget is NOT a
    provider failure, so it must stop the program instead of triggering a fallback.
    """


# ======================================================================
# PART 1: Cost tracking
# ======================================================================
class CostTracker:
    """Record every API call and add up tokens and costs."""

    def __init__(self):
        self.total_cost = 0.0
        self.requests = []  # one dictionary per API call

    def track_request(self, provider, model, input_tokens, output_tokens):
        """Calculate the cost of ONE request, store it and return the cost in USD."""
        pricing = PRICING.get(model, DEFAULT_PRICING)

        # Prices are per 1,000,000 tokens -> divide the token count first
        input_cost = (input_tokens / 1_000_000) * pricing["input"]
        output_cost = (output_tokens / 1_000_000) * pricing["output"]
        cost = input_cost + output_cost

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
        """Return totals across all requests, plus a breakdown per provider."""
        total_input = sum(r["input_tokens"] for r in self.requests)
        total_output = sum(r["output_tokens"] for r in self.requests)

        # Breakdown per provider, e.g. {"openai": {"requests": 2, "cost": 0.0003}, ...}
        by_provider = {}
        for r in self.requests:
            stats = by_provider.setdefault(r["provider"], {"requests": 0, "cost": 0.0})
            stats["requests"] += 1
            stats["cost"] += r["cost"]

        return {
            "total_requests": len(self.requests),
            "total_cost": self.total_cost,
            "total_input_tokens": total_input,
            "total_output_tokens": total_output,
            # max(..., 1) avoids "division by zero" when there are no requests yet
            "average_cost": self.total_cost / max(len(self.requests), 1),
            "by_provider": by_provider,
        }

    def check_budget(self, daily_budget):
        """Raise BudgetExceededError if the budget is used up; warn at 90%."""
        if self.total_cost >= daily_budget:
            raise BudgetExceededError(
                f"Daily budget of ${daily_budget:.2f} exceeded! Current: ${self.total_cost:.4f}"
            )

        percent_used = (self.total_cost / daily_budget) * 100
        if percent_used >= 90:
            print(f"⚠️  Warning: {percent_used:.1f}% of daily budget used")


# ======================================================================
# PART 2: Rate limiting
# ======================================================================
class RateLimiter:
    """Keep a minimum time gap between two calls to the same provider.

    Example: 20 requests/minute -> at least 60 / 20 = 3 seconds between calls.
    The lock makes it safe when several threads call at the same time
    (needed later for the async version, which runs articles in parallel threads).
    """

    def __init__(self, requests_per_minute):
        self.interval = 60.0 / requests_per_minute
        self.last_call = 0.0
        self._lock = threading.Lock()

    def wait(self):
        # Only ONE thread at a time may check and update last_call
        with self._lock:
            elapsed = time.time() - self.last_call
            if elapsed < self.interval:
                time.sleep(self.interval - elapsed)
            self.last_call = time.time()


# ======================================================================
# PART 3: The providers
# ======================================================================
class LLMProviders:
    """Talk to OpenAI and Cohere through one common interface, with fallback."""

    def __init__(self):
        # One client object per provider. The SDKs handle HTTP details for us.
        # max_retries: the OpenAI SDK automatically retries temporary errors
        # (e.g. HTTP 429 "rate limit" or 5xx server errors) with increasing wait times.
        self.openai_client = OpenAI(
            api_key=Config.OPENAI_API_KEY,
            timeout=Config.REQUEST_TIMEOUT,
            max_retries=Config.MAX_RETRIES,
        )
        self.cohere_client = cohere.ClientV2(
            api_key=Config.COHERE_API_KEY,
            timeout=Config.REQUEST_TIMEOUT,
        )

        self.cost_tracker = CostTracker()

        # Separate rate limiters, because every provider has its own limits
        self.openai_limiter = RateLimiter(Config.OPENAI_RPM)  # 500/min -> 0.12 s gap
        self.cohere_limiter = RateLimiter(Config.COHERE_RPM)  # 20/min  -> 3 s gap

    def ask_openai(self, prompt, model=None, max_tokens=500):
        """Send a prompt to OpenAI and return the answer text."""
        model = model or Config.OPENAI_MODEL

        # 1. Check the budget BEFORE spending money (the original lab checked after)
        self.cost_tracker.check_budget(Config.DAILY_BUDGET)

        # 2. Respect the rate limit
        self.openai_limiter.wait()

        # 3. The actual API call
        response = self.openai_client.chat.completions.create(
            model=model,
            messages=[{"role": "user", "content": prompt}],
            max_tokens=max_tokens,  # caps the answer length -> caps the cost
        )
        text = response.choices[0].message.content or ""

        # 4. Real token counts come with the response (OpenAI naming)
        input_tokens = response.usage.prompt_tokens
        output_tokens = response.usage.completion_tokens

        # 5. Record the cost
        cost = self.cost_tracker.track_request("openai", model, input_tokens, output_tokens)
        print(f"    [openai/{model}] {input_tokens} in / {output_tokens} out tokens -> ${cost:.6f}")

        return text

    def ask_cohere(self, prompt, model=None, max_tokens=500):
        """Send a prompt to Cohere and return the answer text."""
        model = model or Config.COHERE_MODEL

        self.cost_tracker.check_budget(Config.DAILY_BUDGET)
        self.cohere_limiter.wait()

        # Same idea as OpenAI, slightly different SDK
        response = self.cohere_client.chat(
            model=model,
            messages=[{"role": "user", "content": prompt}],
            max_tokens=max_tokens,
        )
        # Cohere returns a LIST of content blocks; the first one holds the text
        text = response.message.content[0].text

        # Cohere naming: billed_units = what Cohere actually charges
        billed = response.usage.billed_units
        input_tokens = int(billed.input_tokens or 0)
        output_tokens = int(billed.output_tokens or 0)

        cost = self.cost_tracker.track_request("cohere", model, input_tokens, output_tokens)
        print(f"    [cohere/{model}] {input_tokens} in / {output_tokens} out tokens -> ${cost:.6f}")

        return text

    def ask_with_fallback(self, prompt, primary="openai"):
        """Try the primary provider; if it fails, automatically use the other one.

        Args:
            prompt: The text to send
            primary: "openai" or "cohere"

        Returns:
            {"provider": <name of the provider that answered>, "response": <text>}

        Raises:
            BudgetExceededError: budget used up (no fallback - stop instead)
            RuntimeError: if ALL providers failed
        """
        # Map provider names to methods -> no copy-pasted if/else blocks
        providers = {"openai": self.ask_openai, "cohere": self.ask_cohere}
        if primary not in providers:
            raise ValueError(f"Unknown provider: {primary}")

        # Order: primary first, then every other provider as backup
        order = [primary] + [name for name in providers if name != primary]

        errors = []
        for name in order:
            try:
                print(f"  → Trying {name}...")
                response = providers[name](prompt)
                return {"provider": name, "response": response}

            except BudgetExceededError:
                raise  # out of money -> asking another provider would make it worse

            except Exception as e:
                print(f"  ✗ {name} failed: {e}")
                errors.append(f"{name}: {e}")

        raise RuntimeError("All providers failed -> " + " | ".join(errors))


# ----------------------------------------------------------------------
# Manual test: "python llm_providers.py"
# ----------------------------------------------------------------------
if __name__ == "__main__":
    Config.validate()
    providers = LLMProviders()

    print("\n1) Testing OpenAI:")
    print("Response:", providers.ask_openai("What is Python? Answer in one sentence."))

    print("\n2) Testing Cohere:")
    print("Response:", providers.ask_cohere("What is Python? Answer in one sentence."))

    print("\n3) Testing fallback (OpenAI healthy):")
    result = providers.ask_with_fallback("What is machine learning? Answer in one sentence.")
    print(f"Provider used: {result['provider']} | Response: {result['response']}")

    print("\n4) Testing fallback with a SIMULATED OpenAI failure:")
    # Replace the OpenAI client with one that has an invalid key -> OpenAI returns 401.
    # max_retries=0, because retrying an invalid key makes no sense.
    providers.openai_client = OpenAI(api_key="invalid-key-for-demo", max_retries=0)
    result = providers.ask_with_fallback("What is an API? Answer in one sentence.")
    print(f"Provider used: {result['provider']} | Response: {result['response']}")

    summary = providers.cost_tracker.get_summary()
    print("\n--- Cost summary ---")
    print(f"Total requests: {summary['total_requests']}")
    print(f"Total cost:     ${summary['total_cost']:.6f}")
    for name, stats in summary["by_provider"].items():
        print(f"  {name}: {stats['requests']} requests, ${stats['cost']:.6f}")