"""LLM provider integration with fallback support (OpenAI + Cohere)."""
import threading
import time

import cohere
import tiktoken
from openai import OpenAI

from config import Config

# Pricing in USD per 1 million tokens
PRICING = {
    "gpt-4o-mini": {"input": 0.15, "output": 0.60},
    "gpt-4o": {"input": 2.50, "output": 10.00},
    "command-a-03-2025": {"input": 2.50, "output": 10.00},
}


class CostTracker:
    """Track API costs across providers."""

    def __init__(self):
        self.total_cost = 0.0
        self.requests = []

    def track_request(self, provider, model, input_tokens, output_tokens):
        """Record one request and return its cost."""
        pricing = PRICING.get(model, {"input": 3.0, "output": 15.0})  # Safe default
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
        """Return totals for the cost report."""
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
        """Stop if the budget is used up; warn at 90%."""
        if self.total_cost >= daily_budget:
            raise Exception(
                f"Daily budget of ${daily_budget:.2f} exceeded! Current: ${self.total_cost:.2f}"
            )
        percent_used = (self.total_cost / daily_budget) * 100
        if percent_used >= 90:
            print(f"⚠️  Warning: {percent_used:.1f}% of daily budget used")


def count_tokens(text, model="gpt-4o-mini"):
    """Count tokens with tiktoken; estimate 4 characters per token for other models."""
    try:
        encoding = tiktoken.encoding_for_model(model)
        return len(encoding.encode(text))
    except KeyError:
        # tiktoken only knows OpenAI models (e.g. not Cohere), so we estimate
        return len(text) // 4


class LLMProviders:
    """Manage OpenAI and Cohere with fallback."""

    def __init__(self):
        self.openai_client = OpenAI(api_key=Config.OPENAI_API_KEY)
        self.cohere_client = cohere.ClientV2(api_key=Config.COHERE_API_KEY)
        self.cost_tracker = CostTracker()

        # Rate limiting: minimum seconds between calls
        self.openai_last_call = 0
        self.cohere_last_call = 0
        self.openai_interval = 60.0 / Config.OPENAI_RPM
        self.cohere_interval = 60.0 / Config.COHERE_RPM

        # Locks so parallel threads (async mode) take turns at the rate limiter
        self.openai_lock = threading.Lock()
        self.cohere_lock = threading.Lock()

    def _wait_openai(self):
        """Rate limit OpenAI calls (thread-safe)."""
        with self.openai_lock:
            elapsed = time.time() - self.openai_last_call
            if elapsed < self.openai_interval:
                time.sleep(self.openai_interval - elapsed)
            self.openai_last_call = time.time()

    def _wait_cohere(self):
        """Rate limit Cohere calls (thread-safe; trial key: 1 call every 3 seconds)."""
        with self.cohere_lock:
            elapsed = time.time() - self.cohere_last_call
            if elapsed < self.cohere_interval:
                time.sleep(self.cohere_interval - elapsed)
            self.cohere_last_call = time.time()

    def ask_openai(self, prompt, model=None):
        """Send a prompt to OpenAI and return the answer text."""
        model = model or Config.OPENAI_MODEL
        self._wait_openai()

        response = self.openai_client.chat.completions.create(
            model=model,
            messages=[{"role": "user", "content": prompt}],
        )
        output_text = response.choices[0].message.content

        self.cost_tracker.track_request(
            "openai", model, count_tokens(prompt, model), count_tokens(output_text, model)
        )
        self.cost_tracker.check_budget(Config.DAILY_BUDGET)
        return output_text

    def ask_cohere(self, prompt, model=None):
        """Send a prompt to Cohere and return the answer text."""
        model = model or Config.COHERE_MODEL
        self._wait_cohere()

        response = self.cohere_client.chat(
            model=model,
            max_tokens=1024,
            messages=[{"role": "user", "content": prompt}],
        )
        # Keep only the "text" parts (newer models can also send "thinking" parts)
        output_text = "".join(
            part.text for part in response.message.content if part.type == "text"
        )

        self.cost_tracker.track_request(
            "cohere", model, count_tokens(prompt, model), count_tokens(output_text, model)
        )
        self.cost_tracker.check_budget(Config.DAILY_BUDGET)
        return output_text

    def ask_with_fallback(self, prompt, primary="openai"):
        """
        Ask the primary provider; if it fails, ask the other one.

        Returns:
            Dictionary with the provider used and its response
        """
        secondary = "cohere" if primary == "openai" else "openai"
        ask = {"openai": self.ask_openai, "cohere": self.ask_cohere}

        try:
            print(f"Trying {primary} (primary)...")
            return {"provider": primary, "response": ask[primary](prompt)}
        except Exception as e:
            print(f"✗ Primary provider failed: {e}")
            print(f"Falling back to {secondary}...")
            try:
                return {"provider": secondary, "response": ask[secondary](prompt)}
            except Exception as e2:
                print(f"✗ Secondary provider also failed: {e2}")
                raise Exception("All providers failed") from e2


# Test the module
if __name__ == "__main__":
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
    print(f"Total cost: ${summary['total_cost']:.6f}")
    print(f"Total requests: {summary['total_requests']}")