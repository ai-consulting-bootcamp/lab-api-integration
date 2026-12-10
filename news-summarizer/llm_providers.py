"""Multi-provider LLM integration with fallback."""

import time
from threading import Lock

import tiktoken
import cohere
import httpx

from openai import OpenAI, APIConnectionError, APIStatusError
from cohere.core.api_error import ApiError

from config import Config


# ==========================================
# 1. CUSTOM EXCEPTIONS
# ==========================================

class BudgetExceededError(Exception):
    """Raised when the API budget is exhausted."""

    pass


class ProviderError(Exception):
    """Raised when an AI provider fails."""

    pass


# ==========================================
# 2. TOKEN COUNTING
# Ironhack template
# ==========================================

def count_tokens(text, model="gpt-4o-mini"):
    """Estimate the number of tokens in text."""

    try:
        encoding = tiktoken.encoding_for_model(model)
        return len(encoding.encode(text))

    except KeyError:
        # Approximation for unsupported models
        return max(1, len(text) // 4) if text else 0


# ==========================================
# 3. RATE LIMITING
# ==========================================

class RateLimiter:
    """Control the frequency of API requests."""

    def __init__(self, requests_per_minute):

        if requests_per_minute <= 0:
            raise ValueError("Rate limit must be positive")

        self.min_interval = 60.0 / requests_per_minute
        self.last_call_time = 0.0
        self.lock = Lock()

    def wait(self):
        """Wait when necessary before making a request."""

        with self.lock:

            elapsed = time.monotonic() - self.last_call_time

            if elapsed < self.min_interval:

                wait_time = self.min_interval - elapsed

                print(f"Rate limiting: waiting {wait_time:.2f}s")

                time.sleep(wait_time)

            self.last_call_time = time.monotonic()


# ==========================================
# 4. COST TRACKING
# Based on Ironhack's CostTracker
# ==========================================

class CostTracker:
    """Track token usage and estimated API costs."""

    def __init__(self):

        self.requests = []
        self.total_cost = 0.0
        self.lock = Lock()

    def track_request(
        self,
        provider,
        model,
        input_tokens,
        output_tokens
    ):
        """Calculate and record request cost."""

        pricing = Config.PRICING[provider]

        input_cost = (
            input_tokens * pricing["input"] / 1_000_000
        )

        output_cost = (
            output_tokens * pricing["output"] / 1_000_000
        )

        cost = input_cost + output_cost

        with self.lock:

            self.requests.append({
                "provider": provider,
                "model": model,
                "input_tokens": input_tokens,
                "output_tokens": output_tokens,
                "cost": cost
            })

            self.total_cost += cost

        return cost

    def track(self, provider, input_tokens, output_tokens):
        """Compatibility with our previous implementation."""

        models = {
            "openai": Config.OPENAI_MODEL,
            "cohere": Config.COHERE_MODEL
        }

        return self.track_request(
            provider,
            models[provider],
            input_tokens,
            output_tokens
        )

    def get_total_cost(self):
        """Return accumulated estimated cost."""

        with self.lock:
            return self.total_cost

    def check_budget(self, daily_budget=None):
        """Check whether the budget is exhausted."""

        if daily_budget is None:
            daily_budget = Config.DAILY_BUDGET

        current_cost = self.get_total_cost()

        if current_cost >= daily_budget:

            raise BudgetExceededError(
                f"API budget exceeded: "
                f"${current_cost:.6f} / ${daily_budget:.2f}"
            )

        percent_used = current_cost / daily_budget * 100

        if percent_used >= 90:

            print(
                f"Warning: {percent_used:.1f}% "
                "of API budget used"
            )

        return True

    def get_summary(self):
        """Generate aggregate and provider-level statistics."""

        with self.lock:

            records = list(self.requests)
            total_cost = self.total_cost

        by_provider = {}

        for item in records:

            provider = item["provider"]

            if provider not in by_provider:

                by_provider[provider] = {
                    "calls": 0,
                    "input_tokens": 0,
                    "output_tokens": 0,
                    "cost": 0.0
                }

            stats = by_provider[provider]

            stats["calls"] += 1
            stats["input_tokens"] += item["input_tokens"]
            stats["output_tokens"] += item["output_tokens"]
            stats["cost"] += item["cost"]

        total_requests = len(records)

        return {
            "total_requests": total_requests,
            "total_cost": total_cost,

            "total_input_tokens": sum(
                r["input_tokens"] for r in records
            ),

            "total_output_tokens": sum(
                r["output_tokens"] for r in records
            ),

            "average_cost": (
                total_cost / max(total_requests, 1)
            ),

            "by_provider": by_provider
        }


# ==========================================
# 5. LLM PROVIDERS
# Adapted from Ironhack's provider template
# ==========================================

class LLMProviders:
    """Manage multiple LLM providers with fallback."""

    def __init__(self):

        self.cost_tracker = CostTracker()

        self.openai_limiter = RateLimiter(
            Config.OPENAI_RPM
        )

        self.cohere_limiter = RateLimiter(
            Config.COHERE_RPM
        )

        self.openai_client = OpenAI(
            api_key=Config.OPENAI_API_KEY,
            timeout=Config.REQUEST_TIMEOUT,
            max_retries=0
        )

        self.cohere_client = cohere.ClientV2(
            api_key=Config.COHERE_API_KEY,
            timeout=Config.REQUEST_TIMEOUT
        )

    # --------------------------------------
    # Retry mechanism
    # Revised following AI reviewer feedback
    # --------------------------------------

    def _execute_with_retry(self, operation, provider):
        """Retry known temporary API and network failures."""

        for attempt in range(1, Config.MAX_RETRIES + 1):

            try:

                return operation()

            except BudgetExceededError:

                # Never retry an exhausted budget
                raise

            except (
                APIConnectionError,
                APIStatusError,
                ApiError,
                httpx.TransportError,
                TimeoutError,
                ConnectionError
            ) as error:

                status_code = getattr(
                    error, "status_code", None
                )

                temporary_error = (
                    isinstance(
                        error,
                        (
                            APIConnectionError,
                            httpx.TransportError,
                            TimeoutError,
                            ConnectionError
                        )
                    )
                    or status_code in (408, 429)
                    or (
                        isinstance(status_code, int)
                        and 500 <= status_code < 600
                    )
                )

                print(
                    f"{provider}: attempt "
                    f"{attempt}/{Config.MAX_RETRIES} failed "
                    f"({type(error).__name__})"
                )

                # Permanent API failures or exhausted retries
                # activate the provider fallback mechanism.

                if (
                    not temporary_error
                    or attempt == Config.MAX_RETRIES
                ):

                    raise ProviderError(
                        f"{provider} request failed"
                    ) from error

                # Exponential backoff for temporary failures

                wait_time = 2 ** (attempt - 1)

                print(f"Retrying in {wait_time}s...")

                time.sleep(wait_time)

            # Unexpected programming errors are deliberately
            # not caught by the retry mechanism.

    # --------------------------------------
    # OpenAI
    # --------------------------------------

    def ask_openai(self, prompt):
        """Generate a response using OpenAI."""

        def operation():

            self.cost_tracker.check_budget()
            self.openai_limiter.wait()

            response = self.openai_client.chat.completions.create(
                model=Config.OPENAI_MODEL,
                messages=[
                    {"role": "user", "content": prompt}
                ],
                max_tokens=200,
                temperature=0.3
            )

            output_text = response.choices[0].message.content

            self.cost_tracker.track_request(
                "openai",
                Config.OPENAI_MODEL,
                response.usage.prompt_tokens,
                response.usage.completion_tokens
            )

            self.cost_tracker.check_budget()

            if not output_text:
                raise ProviderError("OpenAI returned empty text")

            return output_text

        return self._execute_with_retry(operation, "openai")

    # --------------------------------------
    # Cohere
    # --------------------------------------

    def ask_cohere(self, prompt):
        """Generate a response using Cohere."""

        def operation():

            self.cost_tracker.check_budget()
            self.cohere_limiter.wait()

            response = self.cohere_client.chat(
                model=Config.COHERE_MODEL,
                messages=[
                    {"role": "user", "content": prompt}
                ],
                max_tokens=200,
                temperature=0.3,
                request_options={"max_retries": 0}
            )

            usage = response.usage.billed_units

            self.cost_tracker.track_request(
                "cohere",
                Config.COHERE_MODEL,
                int(usage.input_tokens),
                int(usage.output_tokens)
            )

            self.cost_tracker.check_budget()

            output_text = "".join(
                item.text
                for item in (response.message.content or [])
                if getattr(item, "text", None)
            )

            if not output_text:
                raise ProviderError("Cohere returned empty text")

            return output_text

        return self._execute_with_retry(operation, "cohere")

    # --------------------------------------
    # Automatic fallback
    # Based on Ironhack's original interface
    # --------------------------------------

    def ask_with_fallback(self, prompt, primary="openai"):
        """Ask primary provider with secondary fallback."""

        methods = {
            "openai": self.ask_openai,
            "cohere": self.ask_cohere
        }

        if primary not in methods:

            raise ValueError(
                "Primary provider must be openai or cohere"
            )

        secondary = (
            "cohere" if primary == "openai" else "openai"
        )

        try:

            print(f"Trying {primary} (primary)...")

            response = methods[primary](prompt)

            return {
                "provider": primary,
                "response": response,
                "fallback_used": False
            }

        except BudgetExceededError:

            # Budget exhaustion must stop processing
            raise

        except ProviderError as error:

            print(f"Primary provider failed: {error}")
            print(f"Falling back to {secondary}...")

            try:

                response = methods[secondary](prompt)

                return {
                    "provider": secondary,
                    "response": response,
                    "fallback_used": True
                }

            except BudgetExceededError:

                raise

            except ProviderError as error:

                raise ProviderError(
                    "All providers failed"
                ) from error


# ==========================================
# 6. TEST THE MODULE
# Ironhack Checkpoint 3
# ==========================================

if __name__ == "__main__":

    Config.validate()

    providers = LLMProviders()

    prompt = "What is Python? Answer in one sentence."

    print("\n--- Testing OpenAI ---")
    print(providers.ask_openai(prompt))

    print("\n--- Testing Cohere ---")
    print(providers.ask_cohere(prompt))

    print("\n--- Testing Fallback Interface ---")

    result = providers.ask_with_fallback(
        "What is machine learning? Answer in one sentence."
    )

    print(f"Provider used: {result['provider']}")
    print(f"Response: {result['response']}")
    print(f"Fallback used: {result['fallback_used']}")

    print("\n--- Estimated Cost Summary ---")

    summary = providers.cost_tracker.get_summary()

    for provider, stats in summary["by_provider"].items():

        print(f"\nProvider: {provider}")
        print(f"API calls: {stats['calls']}")
        print(f"Input tokens: {stats['input_tokens']}")
        print(f"Output tokens: {stats['output_tokens']}")
        print(f"Estimated cost: ${stats['cost']:.6f}")

    print(f"\nTotal requests: {summary['total_requests']}")
    print(f"Total cost: ${summary['total_cost']:.6f}")
    print(f"Average cost: ${summary['average_cost']:.6f}")