"""LLM provider integration with cost tracking, rate limiting and fallback."""
import time
import tiktoken
import cohere
from openai import OpenAI
from config import Config

# Prices in US dollars per 1 million tokens
PRICING = {
    "gpt-4o-mini": {"input": 0.15, "output": 0.60},
    "command-r7b-12-2024": {"input": 0.0375, "output": 0.15},
}


class CostTracker:
    """Keep a running total of API costs."""

    def __init__(self):
        self.total_cost = 0.0
        self.requests = []

    def track_request(self, provider, model, input_tokens, output_tokens):
        """Record one API call and return its cost."""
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
        """Return totals for all recorded calls."""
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
            raise Exception(f"Daily budget of ${daily_budget:.2f} exceeded! Current: ${self.total_cost:.2f}")
        percent_used = (self.total_cost / daily_budget) * 100
        if percent_used >= 90:
            print(f"⚠️  Warning: {percent_used:.1f}% of daily budget used")


def count_tokens(text, model="gpt-4o-mini"):
    """Estimate how many tokens a text has (backup when the API gives no count)."""
    try:
        encoding = tiktoken.encoding_for_model(model)
        return len(encoding.encode(text))
    except KeyError:
        # tiktoken doesn't know this model (e.g. Cohere): about 4 characters per token
        return len(text) // 4


class LLMProviders:
    """Talk to two LLM providers (OpenAI and Cohere), with fallback."""

    def __init__(self):
        self.openai_client = OpenAI(api_key=Config.OPENAI_API_KEY)
        self.cohere_client = cohere.ClientV2(api_key=Config.COHERE_API_KEY)
        self.cost_tracker = CostTracker()

        # Rate limiting: remember when we last called each provider
        self.openai_last_call = 0
        self.cohere_last_call = 0
        self.openai_interval = 60.0 / Config.OPENAI_RPM
        self.cohere_interval = 60.0 / Config.COHERE_RPM

    def _wait_openai(self):
        """Wait if the last OpenAI call was too recent."""
        elapsed = time.time() - self.openai_last_call
        if elapsed < self.openai_interval:
            time.sleep(self.openai_interval - elapsed)
        self.openai_last_call = time.time()

    def _wait_cohere(self):
        """Wait if the last Cohere call was too recent."""
        elapsed = time.time() - self.cohere_last_call
        if elapsed < self.cohere_interval:
            time.sleep(self.cohere_interval - elapsed)
        self.cohere_last_call = time.time()

    def ask_openai(self, prompt, model=None):
        """Send a prompt to OpenAI and return the answer text."""
        if model is None:
            model = Config.OPENAI_MODEL
        self._wait_openai()

        response = self.openai_client.chat.completions.create(
            model=model,
            messages=[{"role": "user", "content": prompt}],
            timeout=Config.REQUEST_TIMEOUT,
        )
        output_text = response.choices[0].message.content

        # Real token counts, reported by OpenAI
        input_tokens = response.usage.prompt_tokens
        output_tokens = response.usage.completion_tokens
        self.cost_tracker.track_request("openai", model, input_tokens, output_tokens)
        self.cost_tracker.check_budget(Config.DAILY_BUDGET)
        return output_text

    def ask_cohere(self, prompt, model=None):
        """Send a prompt to Cohere and return the answer text."""
        if model is None:
            model = Config.COHERE_MODEL
        self._wait_cohere()

        response = self.cohere_client.chat(
            model=model,
            messages=[{"role": "user", "content": prompt}],
        )
        output_text = response.message.content[0].text

        # Real token counts, reported by Cohere (estimate if missing)
        billed = response.usage.billed_units
        input_tokens = int(billed.input_tokens or count_tokens(prompt, model))
        output_tokens = int(billed.output_tokens or count_tokens(output_text, model))
        self.cost_tracker.track_request("cohere", model, input_tokens, output_tokens)
        self.cost_tracker.check_budget(Config.DAILY_BUDGET)
        return output_text

    def ask_with_fallback(self, prompt, primary="openai"):
        """
        Try the primary provider; if it fails, use the other one.

        Returns a dictionary: {"provider": name used, "response": answer text}
        """
        if primary == "openai":
            first_name, first_ask = "openai", self.ask_openai
            second_name, second_ask = "cohere", self.ask_cohere
        else:
            first_name, first_ask = "cohere", self.ask_cohere
            second_name, second_ask = "openai", self.ask_openai

        try:
            print(f"Trying {first_name} (primary)...")
            return {"provider": first_name, "response": first_ask(prompt)}
        except Exception as e:
            print(f"✗ {first_name} failed: {e}")
            print(f"Falling back to {second_name}...")

        try:
            return {"provider": second_name, "response": second_ask(prompt)}
        except Exception as e2:
            print(f"✗ {second_name} also failed: {e2}")
            raise Exception("All providers failed")


# Quick test: runs only when you start this file directly
if __name__ == "__main__":
    providers = LLMProviders()

    print("Testing OpenAI:")
    print(providers.ask_openai("What is Python? Answer in one sentence."))

    print("\nTesting Cohere:")
    print(providers.ask_cohere("What is Python? Answer in one sentence."))

    print("\nTesting fallback:")
    result = providers.ask_with_fallback("What is machine learning? Answer in one sentence.")
    print(f"Provider used: {result['provider']}")
    print(f"Response: {result['response']}")

    summary = providers.cost_tracker.get_summary()
    print(f"\nTotal requests: {summary['total_requests']}")
    print(f"Total cost: ${summary['total_cost']:.6f}")