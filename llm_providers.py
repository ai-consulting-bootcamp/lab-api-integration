"""LLM provider integration with fallback support."""

import time
import tiktoken
import cohere
from threading import Lock
from openai import OpenAI
from config import Config


# Estimated prices per million tokens
PRICING = {
    "gpt-4o-mini": {
        "input": 0.15,
        "output": 0.60
    },
    "gpt-4o": {
        "input": 2.50,
        "output": 10.00
    },
    "command-a-03-2025": {
        "input": 2.50,
        "output": 10.00
    }
}


class BudgetExceeded(Exception):
    """Raised when the estimated budget is reached."""
    pass


class CostTracker:
    """Track estimated API costs."""

    def __init__(self):
        self.total_cost = 0.0
        self.requests = []
        self.lock = Lock()

    def track_request(
        self, provider, model, input_tokens, output_tokens
    ):
        pricing = PRICING.get(
            model,
            {"input": 3.0, "output": 15.0}
        )

        input_cost = (
            input_tokens / 1_000_000
        ) * pricing["input"]

        output_cost = (
            output_tokens / 1_000_000
        ) * pricing["output"]

        cost = input_cost + output_cost

        with self.lock:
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

        with self.lock:
            total_input = sum(
                r["input_tokens"] for r in self.requests
            )

            total_output = sum(
                r["output_tokens"] for r in self.requests
            )

            return {
                "total_requests": len(self.requests),
                "total_cost": self.total_cost,
                "total_input_tokens": total_input,
                "total_output_tokens": total_output,
                "average_cost": (
                    self.total_cost /
                    max(len(self.requests), 1)
                )
            }

    def check_budget(self, daily_budget):

        with self.lock:
            if self.total_cost >= daily_budget:
                raise BudgetExceeded(
                    f"Daily budget of ${daily_budget:.2f} exceeded!"
                )

            percent_used = (
                self.total_cost / daily_budget
            ) * 100

            if percent_used >= 90:
                print(
                    f"Warning: {percent_used:.1f}% of budget used"
                )


def count_tokens(text, model="gpt-4o-mini"):
    """Count or estimate tokens."""

    try:
        encoding = tiktoken.encoding_for_model(model)
        return len(encoding.encode(text))

    except Exception:
        return (len(text) + 3) // 4


class LLMProviders:
    """Manage OpenAI and Cohere."""

    def __init__(self):

        self.openai_client = OpenAI(
            api_key=Config.OPENAI_API_KEY
        )

        self.cohere_client = cohere.ClientV2(
            api_key=Config.COHERE_API_KEY
        )

        self.cost_tracker = CostTracker()

        self.openai_last_call = 0
        self.cohere_last_call = 0

        self.openai_interval = 60.0 / Config.OPENAI_RPM
        self.cohere_interval = 60.0 / Config.COHERE_RPM

        self.openai_lock = Lock()
        self.cohere_lock = Lock()

    def _wait_openai(self):

        with self.openai_lock:
            elapsed = time.monotonic() - self.openai_last_call

            if elapsed < self.openai_interval:
                time.sleep(
                    self.openai_interval - elapsed
                )

            self.openai_last_call = time.monotonic()

    def _wait_cohere(self):

        with self.cohere_lock:
            elapsed = time.monotonic() - self.cohere_last_call

            if elapsed < self.cohere_interval:
                time.sleep(
                    self.cohere_interval - elapsed
                )

            self.cohere_last_call = time.monotonic()

    def ask_openai(self, prompt, model=None):

        if model is None:
            model = Config.OPENAI_MODEL

        self._wait_openai()

        self.cost_tracker.check_budget(
            Config.DAILY_BUDGET
        )

        input_tokens = count_tokens(prompt, model)

        response = self.openai_client.chat.completions.create(
            model=model,
            messages=[
                {"role": "user", "content": prompt}
            ]
        )

        output_text = (
            response.choices[0].message.content or ""
        )

        output_tokens = count_tokens(output_text, model)

        self.cost_tracker.track_request(
            "openai",
            model,
            input_tokens,
            output_tokens
        )

        if not output_text.strip():
            raise ValueError("OpenAI returned no text")

        return output_text

    def ask_cohere(self, prompt, model=None):

        if model is None:
            model = Config.COHERE_MODEL

        self._wait_cohere()

        self.cost_tracker.check_budget(
            Config.DAILY_BUDGET
        )

        input_tokens = count_tokens(prompt, model)

        response = self.cohere_client.chat(
            model=model,
            max_tokens=1024,
            messages=[
                {"role": "user", "content": prompt}
            ]
        )

        output_text = "".join(
            part.text
            for part in (response.message.content or [])
            if part.type == "text"
        )

        output_tokens = count_tokens(output_text, model)

        self.cost_tracker.track_request(
            "cohere",
            model,
            input_tokens,
            output_tokens
        )

        if not output_text.strip():
            raise ValueError("Cohere returned no text")

        return output_text

    def ask_with_fallback(self, prompt, primary="openai"):

        if primary not in ("openai", "cohere"):
            raise ValueError("Unknown provider")

        try:
            if primary == "openai":

                print("Trying OpenAI...")

                response = self.ask_openai(prompt)

                return {
                    "provider": "openai",
                    "response": response
                }

            else:

                print("Trying Cohere...")

                response = self.ask_cohere(prompt)

                return {
                    "provider": "cohere",
                    "response": response
                }

        except BudgetExceeded:
            raise

        except Exception as e:

            print(f"Primary provider failed: {e}")
            print("Falling back to backup provider...")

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

            except BudgetExceeded:
                raise

            except Exception as e2:
                print(f"Backup provider failed: {e2}")
                raise Exception("All providers failed") from e2


# Test the module
if __name__ == "__main__":

    providers = LLMProviders()

    print("\nTesting OpenAI:")

    try:
        response = providers.ask_openai(
            "What is Python? Answer in one sentence."
        )

        print(f"Response: {response}")

    except Exception as e:
        print(f"OpenAI error: {e}")

    print("\nTesting Cohere:")

    try:
        response = providers.ask_cohere(
            "What is Python? Answer in one sentence."
        )

        print(f"Response: {response}")

    except Exception as e:
        print(f"Cohere error: {e}")

    print("\nTesting fallback:")

    try:
        result = providers.ask_with_fallback(
            "What is machine learning? Answer in one sentence."
        )

        print(f"Provider used: {result['provider']}")
        print(f"Response: {result['response']}")

    except Exception as e:
        print(f"Fallback error: {e}")

    summary = providers.cost_tracker.get_summary()

    print("\nCOST SUMMARY")

    print(f"Total cost: ${summary['total_cost']:.4f}")
    print(f"Total requests: {summary['total_requests']}")
    