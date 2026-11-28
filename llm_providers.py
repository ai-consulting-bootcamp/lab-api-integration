"""LLM provider integration with fallback support."""
#retaining the instructor's structure but adapting the Anthropic-specific functionality to Cohere.
import threading # Part 5 safeguard: for thread-safe cost tracking
import time
from openai import OpenAI
import cohere
from config import Config


# Pricing per million tokens (USD)
PRICING = {
    "gpt-4o-mini": {"input": 0.15, "output": 0.60},
    "gpt-4o": {"input": 2.50, "output": 10.00},
    "command-a-03-2025": {"input": 2.50, "output": 10.00}
}


class BudgetExceededError(Exception):
    """Raised when the application budget is exceeded."""
    pass


class CostTracker:
    """Track API costs."""

    def __init__(self):
        self.total_cost = 0.0
        self.requests = []
    # Part 5 safeguard: protect shared cost data during concurrent processing
        self._lock = threading.Lock() 

    def track_request(self, provider, model, input_tokens, output_tokens):
        """Track a single request."""

        pricing = PRICING[model]

        input_cost = (input_tokens / 1_000_000) * pricing["input"]
        output_cost = (output_tokens / 1_000_000) * pricing["output"]

        cost = input_cost + output_cost

        # Part 5 safeguard 1: protect shared cost updates
        with self._lock:
            self.total_cost += cost

            self.requests.append({
                "provider": provider,
                "model": model,
                "input_tokens": input_tokens,
                "output_tokens": output_tokens,
                "cost": cost
            })

        return cost

    def get_summary(self):
        """Get cost summary."""

        # Part 5 safeguard 1: protect shared cost data while reading
        with self._lock:
            total_input = sum(r["input_tokens"] for r in self.requests)
            total_output = sum(r["output_tokens"] for r in self.requests)

            return {
                "total_requests": len(self.requests),
                "total_cost": self.total_cost,
                "total_input_tokens": total_input,
                "total_output_tokens": total_output,
                "average_cost": self.total_cost / max(len(self.requests), 1)
            }

    def check_budget(self, daily_budget):
        """Check if we are within budget."""

        # Part 5 safeguard 1: protect budget checks during concurrent processing
        with self._lock:
            if self.total_cost >= daily_budget:
                raise BudgetExceededError(
                    f"Budget of ${daily_budget:.2f} exceeded!"
                )

            percent_used = (self.total_cost / daily_budget) * 100

            if percent_used >= 90:
                print(f"Warning: {percent_used:.1f}% of budget used")


class LLMProviders:
    """Manage multiple LLM providers with fallback."""

    def __init__(self):

        self.openai_client = OpenAI(
            api_key=Config.OPENAI_API_KEY
        )

        self.cohere_client = cohere.ClientV2(
            api_key=Config.COHERE_API_KEY
        )

        self.cost_tracker = CostTracker()

        # Rate limiting
        self.openai_last_call = 0
        self.cohere_last_call = 0

        # Part 5 safeguard 2: prevent overlapping rate limit checks
        self._openai_lock = threading.Lock()
        self._cohere_lock = threading.Lock()

        self.openai_interval = 60.0 / Config.OPENAI_RPM
        self.cohere_interval = 60.0 / Config.COHERE_RPM

    def _wait_openai(self):
        """Rate limit OpenAI calls."""

        # Part 5 safeguard 2: protect OpenAI request timing
        with self._openai_lock:
            elapsed = time.time() - self.openai_last_call

            if elapsed < self.openai_interval:
                time.sleep(self.openai_interval - elapsed)

            self.openai_last_call = time.time()

    def _wait_cohere(self):
        """Rate limit Cohere calls."""

        # Part 5 safeguard 2: protect Cohere request timing
        with self._cohere_lock:
            elapsed = time.time() - self.cohere_last_call

            if elapsed < self.cohere_interval:
                time.sleep(self.cohere_interval - elapsed)

            self.cohere_last_call = time.time()

    def ask_openai(self, prompt, model=None):
        """Ask OpenAI."""

        if model is None:
            model = Config.OPENAI_MODEL

        self.cost_tracker.check_budget(Config.DAILY_BUDGET)
        self._wait_openai()

        response = self.openai_client.chat.completions.create(
            model=model,
            messages=[
                {"role": "user", "content": prompt}
            ]
        )

        output_text = response.choices[0].message.content

        input_tokens = response.usage.prompt_tokens
        output_tokens = response.usage.completion_tokens

        self.cost_tracker.track_request(
            "openai", model, input_tokens, output_tokens
        )

        self.cost_tracker.check_budget(Config.DAILY_BUDGET)

        return output_text

    def ask_cohere(self, prompt, model=None):
        """Ask Cohere."""

        if model is None:
            model = Config.COHERE_MODEL

        self.cost_tracker.check_budget(Config.DAILY_BUDGET)
        self._wait_cohere()

        response = self.cohere_client.chat(
            model=model,
            max_tokens=1024,
            messages=[
                {"role": "user", "content": prompt}
            ]
        )

        output_text = response.message.content[0].text

        input_tokens = response.usage.billed_units.input_tokens
        output_tokens = response.usage.billed_units.output_tokens

        self.cost_tracker.track_request(
            "cohere", model, input_tokens, output_tokens
        )

        self.cost_tracker.check_budget(Config.DAILY_BUDGET)

        return output_text

    def ask_with_fallback(self, prompt, primary="openai"):
        """Ask with fallback to secondary provider."""

        if primary not in ("openai", "cohere"):
            raise ValueError("Unknown LLM provider")

        try:

            if primary == "openai":
                print("Trying OpenAI (primary)...")
                response = self.ask_openai(prompt)

                return {
                    "provider": "openai",
                    "response": response
                }

            else:
                print("Trying Cohere (primary)...")
                response = self.ask_cohere(prompt)

                return {
                    "provider": "cohere",
                    "response": response
                }

        except BudgetExceededError:
            raise

        except Exception as e:
            print(f"Primary provider failed: {e}")
            print("Falling back to secondary provider...")

            try:

                if primary == "openai":
                    response = self.ask_cohere(prompt)

                    return {
                        "provider": "cohere",
                        "response": response
                    }

                else:
                    response = self.ask_openai(prompt)

                    return {
                        "provider": "openai",
                        "response": response
                    }

            except BudgetExceededError:
                raise

            except Exception as e2:
                print(f"Secondary provider also failed: {e2}")
                raise Exception("All providers failed") from e2


# Test the module
if __name__ == "__main__":

    providers = LLMProviders()

    # Test OpenAI
    print("Testing OpenAI:")

    response = providers.ask_openai(
        "What is Python? Answer in one sentence."
    )

    print(f"Response: {response}\n")

    # Test Cohere
    print("Testing Cohere:")

    response = providers.ask_cohere(
        "What is Python? Answer in one sentence."
    )

    print(f"Response: {response}\n")

    # Test fallback mechanism
    print("Testing fallback:")

    result = providers.ask_with_fallback(
        "What is machine learning? Answer in one sentence."
    )

    print(f"Provider: {result['provider']}")
    print(f"Response: {result['response']}")

    # Display cost summary
    print("\nCost Summary:")

    summary = providers.cost_tracker.get_summary()

    for key, value in summary.items():
        print(f"{key}: {value}")