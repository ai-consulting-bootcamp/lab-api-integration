"""LLM provider integration with fallback support.

Two providers (OpenAI + Anthropic), one cost tracker shared by both,
a simple rate limiter per provider, and fallback from one to the other.
"""
import time
import tiktoken
from openai import OpenAI
from anthropic import Anthropic
from config import Config

# Pricing in USD per million tokens (input / output).
# OpenAI prices come from the lab template. Claude prices from
# platform.claude.com/docs/en/about-claude/pricing (checked 2026-12-10).
# Prices change: check before quoting costs to anyone.
PRICING = {
    "gpt-4o-mini": {"input": 0.15, "output": 0.60},
    "gpt-4o": {"input": 2.50, "output": 10.00},
    # Haiku 5.5 price for prompts up to 100k tokens (ours are far smaller)
    "claude-haiku-5-5": {"input": 0.10, "output": 0.50},
    "claude-sonnet-5-5": {"input": 2.00, "output": 10.00},
}


class BudgetExceededError(Exception):
    """Raised when the daily budget is used up.

    Decision: a separate error type, so the fallback logic can tell
    "provider is down" (try the other one) apart from "we're out of budget"
    (stop: switching provider would only spend more money).
    """


class CostTracker:
    """Track API costs across all providers."""

    def __init__(self):
        self.total_cost = 0.0
        self.requests = []

    def track_request(self, provider, model, input_tokens, output_tokens):
        """Record one request and return its cost in USD."""
        if model not in PRICING:
            # Decision: warn instead of silently assuming a price, so a new or
            # misspelled model never makes spending invisible.
            print(f"⚠️  No price for model '{model}', using Sonnet-level price as a safe overestimate")
        pricing = PRICING.get(model, {"input": 3.0, "output": 15.0})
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
    """Estimate tokens in a text BEFORE sending it.

    Only an estimate: the cost tracker uses the exact counts the APIs return.
    tiktoken only knows OpenAI models, so other models use ~4 characters/token.
    """
    try:
        encoding = tiktoken.encoding_for_model(model)
        return len(encoding.encode(text))
    except Exception:
        return len(text) // 4


class LLMProviders:
    """Manage multiple LLM providers with fallback."""

    def __init__(self):
        # Decision: pass MAX_RETRIES and REQUEST_TIMEOUT from config to the SDKs.
        # Both SDKs already retry transient errors (429, 5xx, timeouts) with
        # exponential backoff, so this uses the config values instead of
        # leaving them unused, and avoids writing a second retry loop on top.
        self.openai_client = OpenAI(
            api_key=Config.OPENAI_API_KEY,
            max_retries=Config.MAX_RETRIES,
            timeout=Config.REQUEST_TIMEOUT,
        )
        self.anthropic_client = Anthropic(
            api_key=Config.ANTHROPIC_API_KEY,
            max_retries=Config.MAX_RETRIES,
            timeout=Config.REQUEST_TIMEOUT,
        )
        self.cost_tracker = CostTracker()

        # Rate limiting: minimum seconds between calls to each provider
        self.openai_last_call = 0
        self.anthropic_last_call = 0
        self.openai_interval = 60.0 / Config.OPENAI_RPM        # 0.12 s
        self.anthropic_interval = 60.0 / Config.ANTHROPIC_RPM  # 1.2 s

    def _wait_openai(self):
        """Rate limit OpenAI calls."""
        elapsed = time.time() - self.openai_last_call
        if elapsed < self.openai_interval:
            time.sleep(self.openai_interval - elapsed)
        self.openai_last_call = time.time()

    def _wait_anthropic(self):
        """Rate limit Anthropic calls."""
        elapsed = time.time() - self.anthropic_last_call
        if elapsed < self.anthropic_interval:
            time.sleep(self.anthropic_interval - elapsed)
        self.anthropic_last_call = time.time()

    def ask_openai(self, prompt, model=None):
        """Ask OpenAI and track the exact cost."""
        if model is None:
            model = Config.OPENAI_MODEL

        # Decision: check the budget BEFORE the call. The template only
        # checked after, so the call that broke the budget was already paid.
        self.cost_tracker.check_budget(Config.DAILY_BUDGET)
        self._wait_openai()

        response = self.openai_client.chat.completions.create(
            model=model,
            messages=[{"role": "user", "content": prompt}],
        )

        output_text = response.choices[0].message.content

        # Decision: use the exact token counts the API returns (response.usage)
        # instead of estimating with tiktoken, as taught in the Integration
        # Patterns lesson. The API knows exactly what it billed.
        input_tokens = response.usage.prompt_tokens
        output_tokens = response.usage.completion_tokens

        self.cost_tracker.track_request("openai", model, input_tokens, output_tokens)
        self.cost_tracker.check_budget(Config.DAILY_BUDGET)  # warns at 90%

        return output_text

    def ask_anthropic(self, prompt, model=None):
        """Ask Anthropic and track the exact cost."""
        if model is None:
            model = Config.ANTHROPIC_MODEL

        self.cost_tracker.check_budget(Config.DAILY_BUDGET)
        self._wait_anthropic()

        response = self.anthropic_client.messages.create(
            model=model,
            max_tokens=1024,  # caps output length, which caps the cost per call
            messages=[{"role": "user", "content": prompt}],
        )

        output_text = response.content[0].text

        # Anthropic names the fields differently from OpenAI
        input_tokens = response.usage.input_tokens
        output_tokens = response.usage.output_tokens

        self.cost_tracker.track_request("anthropic", model, input_tokens, output_tokens)
        self.cost_tracker.check_budget(Config.DAILY_BUDGET)

        return output_text

    def ask_with_fallback(self, prompt, primary="openai"):
        """
        Ask with fallback to the secondary provider.

        Args:
            prompt: Question to ask
            primary: Primary provider ("openai" or "anthropic")

        Returns:
            Dictionary with provider used and response
        """
        try:
            if primary == "openai":
                print("Trying OpenAI (primary)...")
                response = self.ask_openai(prompt)
                return {"provider": "openai", "response": response}
            else:
                print("Trying Anthropic (primary)...")
                response = self.ask_anthropic(prompt)
                return {"provider": "anthropic", "response": response}

        except BudgetExceededError:
            # No fallback when out of budget: the other provider costs money too
            raise

        except Exception as e:
            print(f"✗ Primary provider failed: {e}")
            print("Falling back to secondary provider...")

            try:
                if primary == "openai":
                    response = self.ask_anthropic(prompt)
                    return {"provider": "anthropic", "response": response}
                else:
                    response = self.ask_openai(prompt)
                    return {"provider": "openai", "response": response}

            except Exception as e2:
                print(f"✗ Secondary provider also failed: {e2}")
                raise Exception("All providers failed") from e2


# Test the module
if __name__ == "__main__":
    providers = LLMProviders()

    print("Testing OpenAI:")
    response = providers.ask_openai("What is Python? Answer in one sentence.")
    print(f"Response: {response}\n")

    print("Testing Anthropic:")
    response = providers.ask_anthropic("What is Python? Answer in one sentence.")
    print(f"Response: {response}\n")

    print("Testing fallback:")
    result = providers.ask_with_fallback("What is machine learning? Answer in one sentence.")
    print(f"Provider used: {result['provider']}")
    print(f"Response: {result['response']}\n")

    summary = providers.cost_tracker.get_summary()
    print(f"Total cost: ${summary['total_cost']:.6f}")
    print(f"Total requests: {summary['total_requests']}")
    print(f"Tokens: {summary['total_input_tokens']} input + {summary['total_output_tokens']} output")
    