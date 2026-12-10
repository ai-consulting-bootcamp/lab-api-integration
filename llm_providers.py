
import json
from datetime import date
from pathlib import Path
import time
import tiktoken

from openai import OpenAI
import cohere


class CostTracker:
    """Track API usage and estimated costs across providers."""

    # Prices in USD per 1 million tokens.
    PRICING = {
        "gpt-6-luna": {
            "input": 0.10,
            "output": 0.50,
        },
        "command-r-08-2024": {
            "input": 0.15,
            "output": 0.60,
        },
    }

    def __init__(self, daily_budget, storage_path=None):
        self.daily_budget = daily_budget
        self.storage_path = Path(storage_path) if storage_path else None
        self.today = date.today().isoformat()
        self.requests = []
        self.total_cost = 0.0
        self.stored_records = []

        if self.storage_path and self.storage_path.exists():
            try:
                self.stored_records = json.loads(
                    self.storage_path.read_text(encoding="utf-8")
                )

                if not isinstance(self.stored_records, list):
                    raise ValueError("Usage data must be a list.")

            except (json.JSONDecodeError, ValueError) as exc:
                raise RuntimeError(
                    "The usage history file is invalid. "
                    "Please check .usage.json before continuing."
                ) from exc

            # Restore today's usage only.
            self.requests = [
                record for record in self.stored_records
                if record.get("date") == self.today
            ]

            self.total_cost = sum(
                record["cost"] for record in self.requests
            )

    def track_request(
        self,
        provider,
        model,
        input_tokens,
        output_tokens,
        estimated=False,
    ):
        """Calculate, record and save the cost of one request."""

        if model not in self.PRICING:
            raise ValueError(
                f"No pricing configured for model: {model}"
            )

        pricing = self.PRICING[model]

        input_cost = (
            input_tokens / 1_000_000
        ) * pricing["input"]

        output_cost = (
            output_tokens / 1_000_000
        ) * pricing["output"]

        cost = input_cost + output_cost

        record = {
            "date": self.today,
            "provider": provider,
            "model": model,
            "input_tokens": input_tokens,
            "output_tokens": output_tokens,
            "estimated": estimated,
            "cost": cost,
        }

        self.requests.append(record)
        self.total_cost += cost

        if self.storage_path:
            self.stored_records.append(record)
            self.storage_path.write_text(
                json.dumps(self.stored_records, indent=2),
                encoding="utf-8",
            )

        return cost

    def get_summary(self):
        """Return today's usage and cost summary."""

        return {
            "total_requests": len(self.requests),
            "total_cost": self.total_cost,
            "total_input_tokens": sum(
                request["input_tokens"]
                for request in self.requests
            ),
            "total_output_tokens": sum(
                request["output_tokens"]
                for request in self.requests
            ),
        }

    def check_budget(self):
        """Check whether today's budget has been reached."""

        if self.total_cost >= self.daily_budget:
            raise RuntimeError(
                f"Daily budget of ${self.daily_budget:.4f} "
                f"reached. Current cost: ${self.total_cost:.6f}"
            )

        if self.total_cost >= self.daily_budget * 0.90:
            print("Warning: 90% or more of the daily budget used.")


class LLMProviders:
    """Manage OpenAI and Cohere with rate limiting and usage tracking."""

    def __init__(self, settings):
        self.settings = settings

        self.cost_tracker = CostTracker(
            settings.daily_budget_usd,
            storage_path=Path(__file__).resolve().with_name(".usage.json"),
        )

        self.openai_client = OpenAI(
            api_key=settings.openai_api_key
        )

        self.cohere_client = cohere.ClientV2(
            api_key=settings.cohere_api_key
        )

        self.last_call = {
            "openai": 0.0,
            "cohere": 0.0,
        }

        # Local request pacing intervals.
        self.intervals = {
            "openai": 60.0 / 500,
            "cohere": 60.0 / 50,
        }

        self.usage = []

    def _wait_if_needed(self, provider):
        """Pause when necessary to respect local request pacing."""

        elapsed = time.monotonic() - self.last_call[provider]
        wait_time = self.intervals[provider] - elapsed

        if wait_time > 0:
            time.sleep(wait_time)

        self.last_call[provider] = time.monotonic()

    @staticmethod
    def count_tokens(text, model="gpt-6-luna"):
        """Count tokens or provide a clearly marked estimate."""

        try:
            encoding = tiktoken.encoding_for_model(model)
            return len(encoding.encode(text)), False
        except (KeyError, ValueError):
            return max(1, len(text) // 4), True

    def ask_openai(self, prompt, model=None):
        """Send a prompt to OpenAI and track its usage and cost."""

        model = model or self.settings.openai_model

        self.cost_tracker.check_budget()
        self._wait_if_needed("openai")

        response = self.openai_client.chat.completions.create(
            model=model,
            messages=[{"role": "user", "content": prompt}],
        )

        output = response.choices[0].message.content

        if not output:
            raise RuntimeError("OpenAI returned an empty response.")

        usage = response.usage

        if usage:
            input_tokens = usage.prompt_tokens
            output_tokens = usage.completion_tokens
            estimated = False
        else:
            input_tokens, estimated_input = self.count_tokens(
                prompt, model
            )
            output_tokens, estimated_output = self.count_tokens(
                output, model
            )
            estimated = estimated_input or estimated_output

        self.usage.append({
            "provider": "openai",
            "model": model,
            "input_tokens": input_tokens,
            "output_tokens": output_tokens,
            "estimated": estimated,
        })

        self.cost_tracker.track_request(
            provider="openai",
            model=model,
            input_tokens=input_tokens,
            output_tokens=output_tokens,
            estimated=estimated,
        )

        self.cost_tracker.check_budget()

        return output

    def ask_cohere(self, prompt, model=None):
        """Send a prompt to Cohere and track its usage and cost."""

        model = model or self.settings.cohere_model

        self.cost_tracker.check_budget()
        self._wait_if_needed("cohere")

        response = self.cohere_client.chat(
            model=model,
            messages=[{"role": "user", "content": prompt}],
        )

        output = response.message.content[0].text

        if not output:
            raise RuntimeError("Cohere returned an empty response.")

        usage = getattr(response, "usage", None)
        billed_units = getattr(usage, "billed_units", None)
        token_usage = getattr(usage, "tokens", None)

        if billed_units:
            input_tokens = billed_units.input_tokens
            output_tokens = billed_units.output_tokens
            estimated = False

        elif token_usage:
            input_tokens = token_usage.input_tokens
            output_tokens = token_usage.output_tokens
            estimated = True

        else:
            input_tokens, _ = self.count_tokens(prompt, model)
            output_tokens, _ = self.count_tokens(output, model)
            estimated = True

        self.usage.append({
            "provider": "cohere",
            "model": model,
            "input_tokens": input_tokens,
            "output_tokens": output_tokens,
            "estimated": estimated,
        })

        self.cost_tracker.track_request(
            provider="cohere",
            model=model,
            input_tokens=input_tokens,
            output_tokens=output_tokens,
            estimated=estimated,
        )

        self.cost_tracker.check_budget()

        return output
