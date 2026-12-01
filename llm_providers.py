"""LLM provider abstractions, rate limiting, fallback routing, and cost tracking."""
import os
import time
from abc import ABC, abstractmethod
from typing import Optional
import cohere
from openai import OpenAI
from config import Config

# Pricing in USD per 1 million tokens
PRICING = {
    "gpt-4o-mini": {"input": 0.15, "output": 0.60},
    "gpt-4o": {"input": 2.50, "output": 10.00},
    "command-r7b-12-2024": {"input": 0.0375, "output": 0.15},
    "command-r-08-2024": {"input": 0.15, "output": 0.60},
    "command-a-03-2025": {"input": 2.50, "output": 10.00},
}


def estimate_tokens(text: str) -> int:
    """Estimate token count from character length."""
    if not text:
        return 0
    return max(1, len(text) // 4)


class CostTracker:
    """Tracks token usage and estimated request cost against a daily budget."""

    def __init__(self, daily_budget: Optional[float] = None):
        env_budget = os.getenv("DAILY_BUDGET", "5.00")
        default_budget = getattr(Config, "DAILY_BUDGET", float(env_budget))
        self.daily_budget = float(daily_budget if daily_budget is not None else default_budget)
        self.total_cost = 0.0
        self.requests: list[dict] = []

    def track_request(
        self,
        provider: str,
        model: str,
        input_tokens: int,
        output_tokens: int,
    ) -> float:
        """Record a single generation call and return its estimated cost in USD."""
        rates = PRICING.get(model, {"input": 0.15, "output": 0.60})
        cost = (input_tokens / 1_000_000) * rates["input"] + (
            output_tokens / 1_000_000
        ) * rates["output"]

        self.total_cost += cost
        self.requests.append(
            {
                "provider": provider,
                "model": model,
                "input_tokens": input_tokens,
                "output_tokens": output_tokens,
                "cost": cost,
            }
        )
        return cost

    def check_budget(self, daily_budget: Optional[float] = None) -> None:
        """Raise if total spend reaches or exceeds the configured daily budget."""
        budget = float(daily_budget if daily_budget is not None else self.daily_budget)
        if budget <= 0:
            return
        if self.total_cost >= budget:
            raise RuntimeError(
                f"Daily budget of ${budget:.2f} reached or exceeded "
                f"(current spend: ${self.total_cost:.6f})."
            )
        pct_used = (self.total_cost / budget) * 100
        if pct_used >= 90:
            print(f"Warning: {pct_used:.1f}% of daily budget (${budget:.2f}) used.")

    def get_summary(self) -> dict:
        """Return aggregated token and cost metrics."""
        total_input = sum(r["input_tokens"] for r in self.requests)
        total_output = sum(r["output_tokens"] for r in self.requests)
        count = len(self.requests)
        return {
            "total_requests": count,
            "total_input_tokens": total_input,
            "total_output_tokens": total_output,
            "total_tokens": total_input + total_output,
            "total_cost": self.total_cost,
            "average_cost": self.total_cost / max(count, 1),
        }


class BaseLLMProvider(ABC):
    """Abstract base class for LLM providers with basic rate limiting."""

    def __init__(self, rpm: int = 30, cost_tracker: Optional[CostTracker] = None):
        self.rpm = max(1, rpm)
        self.min_interval = 60.0 / self.rpm
        self.last_call_time = 0.0
        self.cost_tracker = cost_tracker or CostTracker()

    def _wait_for_rate_limit(self) -> None:
        elapsed = time.time() - self.last_call_time
        if elapsed < self.min_interval:
            time.sleep(self.min_interval - elapsed)
        self.last_call_time = time.time()

    def _record_usage(self, provider_name: str, model: str, prompt: str, output_text: str) -> None:
        in_tokens = estimate_tokens(prompt)
        out_tokens = estimate_tokens(output_text)
        self.cost_tracker.track_request(provider_name, model, in_tokens, out_tokens)
        self.cost_tracker.check_budget()

    @abstractmethod
    def generate(self, prompt: str, system_prompt: str = "", max_tokens: int = 500) -> str:
        """Generate completion text from a prompt."""


class OpenAIProvider(BaseLLMProvider):
    """OpenAI chat completion provider."""

    def __init__(
        self,
        api_key: Optional[str] = None,
        model: Optional[str] = None,
        rpm: int = 60,
        cost_tracker: Optional[CostTracker] = None,
    ):
        super().__init__(rpm=rpm, cost_tracker=cost_tracker)
        key = api_key or getattr(Config, "OPENAI_API_KEY", None) or os.getenv("OPENAI_API_KEY")
        if not key:
            raise ValueError("OPENAI_API_KEY is not set.")
        self.model = model or getattr(Config, "OPENAI_MODEL", None) or os.getenv(
            "OPENAI_MODEL", "gpt-4o-mini"
        )
        self.client = OpenAI(api_key=key)

    def generate(self, prompt: str, system_prompt: str = "", max_tokens: int = 500) -> str:
        self._wait_for_rate_limit()
        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})

        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=messages,
                max_tokens=max_tokens,
            )
            content = response.choices[0].message.content or ""
            output_text = content.strip()
            self._record_usage("openai", self.model, f"{system_prompt}\n{prompt}", output_text)
            return output_text
        except Exception as exc:
            raise RuntimeError(f"OpenAI request failed: {exc}") from exc


class CohereProvider(BaseLLMProvider):
    """Cohere chat completion provider using ClientV2."""

    def __init__(
        self,
        api_key: Optional[str] = None,
        model: Optional[str] = None,
        rpm: int = 20,
        cost_tracker: Optional[CostTracker] = None,
    ):
        super().__init__(rpm=rpm, cost_tracker=cost_tracker)
        key = api_key or getattr(Config, "COHERE_API_KEY", None) or os.getenv("COHERE_API_KEY")
        if not key:
            raise ValueError("COHERE_API_KEY is not set.")
        self.model = model or getattr(Config, "COHERE_MODEL", None) or os.getenv(
            "COHERE_MODEL", "command-r7b-12-2024"
        )
        self.client = cohere.ClientV2(api_key=key)

    def generate(self, prompt: str, system_prompt: str = "", max_tokens: int = 500) -> str:
        self._wait_for_rate_limit()
        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})

        try:
            response = self.client.chat(
                model=self.model,
                messages=messages,
                max_tokens=max_tokens,
            )
            parts = []
            if response.message and response.message.content:
                for item in response.message.content:
                    text = getattr(item, "text", None)
                    if text:
                        parts.append(text)
            output_text = "".join(parts).strip()
            self._record_usage("cohere", self.model, f"{system_prompt}\n{prompt}", output_text)
            return output_text
        except Exception as exc:
            raise RuntimeError(f"Cohere request failed: {exc}") from exc


def get_llm_provider(
    provider_name: str,
    cost_tracker: Optional[CostTracker] = None,
) -> BaseLLMProvider:
    """Factory returning an initialized LLM provider by name."""
    normalized = (provider_name or "").strip().lower()
    if normalized == "openai":
        return OpenAIProvider(cost_tracker=cost_tracker)
    if normalized == "cohere":
        return CohereProvider(cost_tracker=cost_tracker)
    raise ValueError(f"Unsupported LLM provider: '{provider_name}'. Choose 'openai' or 'cohere'.")
