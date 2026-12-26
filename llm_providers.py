"""OpenAI and Anthropic adapters, cost accounting, throttling, and fallback."""

from __future__ import annotations

import time
from typing import Any

import tiktoken
from anthropic import Anthropic
from openai import OpenAI

from config import Config

PRICING = {
    "gpt-4o-mini": {"input": 0.15, "output": 0.60},
    "gpt-4o": {"input": 2.50, "output": 10.00},
    "claude-3-5-sonnet-20241022": {"input": 3.00, "output": 15.00},
}


class CostTracker:
    def __init__(self):
        self.total_cost = 0.0
        self.requests: list[dict[str, Any]] = []

    def track_request(self, provider: str, model: str, input_tokens: int, output_tokens: int) -> float:
        pricing = PRICING.get(model, {"input": 3.0, "output": 15.0})
        cost = input_tokens / 1_000_000 * pricing["input"] + output_tokens / 1_000_000 * pricing["output"]
        self.total_cost += cost
        self.requests.append({"provider": provider, "model": model, "input_tokens": input_tokens, "output_tokens": output_tokens, "cost": cost})
        return cost

    def get_summary(self) -> dict[str, float | int]:
        return {"total_requests": len(self.requests), "total_cost": self.total_cost,
                "total_input_tokens": sum(r["input_tokens"] for r in self.requests),
                "total_output_tokens": sum(r["output_tokens"] for r in self.requests),
                "average_cost": self.total_cost / max(len(self.requests), 1)}

    def check_budget(self, daily_budget: float) -> None:
        if self.total_cost > daily_budget:
            raise RuntimeError(f"Daily budget of ${daily_budget:.2f} exceeded! Current: ${self.total_cost:.2f}")
        if self.total_cost / daily_budget >= 0.9:
            print(f"⚠️ Warning: {self.total_cost / daily_budget * 100:.1f}% of daily budget used")


def count_tokens(text: str, model: str = "gpt-4o-mini") -> int:
    try:
        return len(tiktoken.encoding_for_model(model).encode(text))
    except Exception:
        return max(1, len(text) // 4)


class LLMProviders:
    def __init__(self, openai_client: Any = None, anthropic_client: Any = None):
        self.openai_client = openai_client or OpenAI(api_key=Config.OPENAI_API_KEY)
        self.anthropic_client = anthropic_client or Anthropic(api_key=Config.ANTHROPIC_API_KEY)
        self.cost_tracker = CostTracker()
        self.openai_last_call = 0.0
        self.anthropic_last_call = 0.0

    @staticmethod
    def _wait(last_call: float, interval: float) -> float:
        elapsed = time.time() - last_call
        if elapsed < interval:
            time.sleep(interval - elapsed)
        return time.time()

    def ask_openai(self, prompt: str, model: str | None = None) -> str:
        model = model or Config.OPENAI_MODEL
        self.openai_last_call = self._wait(self.openai_last_call, 60.0 / Config.OPENAI_RPM)
        response = self.openai_client.chat.completions.create(model=model, messages=[{"role": "user", "content": prompt}])
        output = response.choices[0].message.content or ""
        self.cost_tracker.track_request("openai", model, count_tokens(prompt, model), count_tokens(output, model))
        self.cost_tracker.check_budget(Config.DAILY_BUDGET)
        return output

    def ask_anthropic(self, prompt: str, model: str | None = None) -> str:
        model = model or Config.ANTHROPIC_MODEL
        self.anthropic_last_call = self._wait(self.anthropic_last_call, 60.0 / Config.ANTHROPIC_RPM)
        response = self.anthropic_client.messages.create(model=model, max_tokens=1024, messages=[{"role": "user", "content": prompt}])
        output = response.content[0].text
        self.cost_tracker.track_request("anthropic", model, count_tokens(prompt, model), count_tokens(output, model))
        self.cost_tracker.check_budget(Config.DAILY_BUDGET)
        return output

    def ask_with_fallback(self, prompt: str, primary: str = "openai") -> dict[str, str]:
        first, second = (self.ask_openai, self.ask_anthropic) if primary == "openai" else (self.ask_anthropic, self.ask_openai)
        try:
            print(f"Trying {primary.title()} (primary)...")
            return {"provider": primary, "response": first(prompt)}
        except Exception as exc:
            print(f"✗ Primary provider failed: {exc}; falling back...")
            fallback = "anthropic" if primary == "openai" else "openai"
            try:
                return {"provider": fallback, "response": second(prompt)}
            except Exception as fallback_exc:
                raise RuntimeError("All providers failed") from fallback_exc


if __name__ == "__main__":
    Config.validate()
