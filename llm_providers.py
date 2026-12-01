#Part 3: LLM Provider Integration
#Step 6: Create LLM Providers Module

"""LLM provider integration with fallback support (OpenAI + Google Gemini)."""
import time
import tiktoken
from openai import OpenAI
from google import genai
from config import Config

# Pricing (per million tokens, USD)
PRICING = {
    "gpt-4o-mini": {"input": 0.15, "output": 0.60},
    "gpt-4o": {"input": 2.50, "output": 10.00},
    "gemini-4-hydrogen": {"input": 0.15, "output": 0.60},
    "gemini-4-carbon": {"input": 1.25, "output": 5.00},
}


class CostTracker:
    """Track API costs."""

    def __init__(self):
        self.total_cost = 0.0
        self.requests = []

    def track_request(self, provider, model, input_tokens, output_tokens):
        """Track a single request."""
        pricing = PRICING.get(model, {"input": 0.50, "output": 1.50})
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
        """Check if we're within budget."""
        if self.total_cost >= daily_budget:
            raise Exception(
                f"Daily budget of ${daily_budget:.2f} exceeded! Current: ${self.total_cost:.2f}"
            )
        percent_used = (self.total_cost / daily_budget) * 100
        if percent_used >= 90:
            print(f"⚠️  Warning: {percent_used:.1f}% of daily budget used")


def count_tokens(text, model="gpt-4o-mini"):
    """Count tokens in text."""
    try:
        encoding = tiktoken.encoding_for_model(model)
        return len(encoding.encode(text))
    except Exception:
        return len(text) // 4


class LLMProviders:
    """Manage multiple LLM providers with fallback."""

    def __init__(self):
        self.openai_client = OpenAI(api_key=Config.OPENAI_API_KEY)
        self.google_client = genai.Client(api_key=Config.GOOGLE_API_KEY)
        self.cost_tracker = CostTracker()

        # Rate limiting
        self.openai_last_call = 0
        self.google_last_call = 0
        self.openai_interval = 60.0 / getattr(Config, "OPENAI_RPM", 60)
        self.google_interval = 60.0 / getattr(Config, "GOOGLE_RPM", 15)

    def _wait_openai(self):
        """Rate limit OpenAI calls."""
        elapsed = time.time() - self.openai_last_call
        if elapsed < self.openai_interval:
            time.sleep(self.openai_interval - elapsed)
        self.openai_last_call = time.time()

    def _wait_google(self):
        """Rate limit Google Gemini calls."""
        elapsed = time.time() - self.google_last_call
        if elapsed < self.google_interval:
            time.sleep(self.google_interval - elapsed)
        self.google_last_call = time.time()

    def ask_openai(self, prompt, model=None):
        """Ask OpenAI."""
        if model is None:
            model = Config.OPENAI_MODEL

        self._wait_openai()
        input_tokens = count_tokens(prompt, model)

        response = self.openai_client.chat.completions.create(
            model=model,
            messages=[{"role": "user", "content": prompt}],
        )

        output_text = response.choices[0].message.content
        output_tokens = count_tokens(output_text, model)

        self.cost_tracker.track_request("openai", model, input_tokens, output_tokens)
        self.cost_tracker.check_budget(getattr(Config, "DAILY_BUDGET", 5.0))
        return output_text

    def ask_gemini(self, prompt, model=None):
        """Ask Google Gemini."""
        if model is None:
            model = getattr(Config, "GOOGLE_MODEL", "gemini-4-hydrogen")

        self._wait_google()
        input_tokens = count_tokens(prompt, model)

        response = self.google_client.models.generate_content(
            model=model,
            contents=prompt,
        )

        output_text = (response.text or "").strip()
        output_tokens = count_tokens(output_text, model)

        self.cost_tracker.track_request("gemini", model, input_tokens, output_tokens)
        self.cost_tracker.check_budget(getattr(Config, "DAILY_BUDGET", 5.0))
        return output_text

    def ask_with_fallback(self, prompt, primary="openai"):
        """Ask with fallback to secondary provider."""
        try:
            if primary == "openai":
                print("Trying OpenAI (primary)...")
                response = self.ask_openai(prompt)
                return {"provider": "openai", "response": response}
            else:
                print("Trying Gemini (primary)...")
                response = self.ask_gemini(prompt)
                return {"provider": "gemini", "response": response}

        except Exception as e:
            print(f"✗ Primary provider failed: {e}")
            print("Falling back to secondary provider...")

            try:
                if primary == "openai":
                    response = self.ask_gemini(prompt)
                    return {"provider": "gemini", "response": response}
                else:
                    response = self.ask_openai(prompt)
                    return {"provider": "openai", "response": response}

            except Exception as e2:
                print(f"✗ Secondary provider also failed: {e2}")
                raise Exception("All providers failed")


if __name__ == "__main__":
    providers = LLMProviders()

    print("Testing OpenAI:")
    response = providers.ask_openai("What is Python? Answer in one sentence.")
    print(f"Response: {response}\n")

    print("Testing Gemini:")
    response = providers.ask_gemini("What is Python? Answer in one sentence.")
    print(f"Response: {response}\n")

    print("Testing fallback:")
    result = providers.ask_with_fallback("What is machine learning? Answer in one sentence.")
    print(f"Provider used: {result['provider']}")
    print(f"Response: {result['response']}\n")

    summary = providers.cost_tracker.get_summary()
    print(f"Total cost: ${summary['total_cost']:.6f}")
    print(f"Total requests: {summary['total_requests']}")



    #Checkpoint 3: Run python llm_providers.py - it should test both providers and show cost tracking.
    #(.venv) (base) PS C:\Users\deuts\Documents\AI-AA\lab-6.1-api-integration> python .\llm_providers.py
# Configuration validated for development environment
#Testing OpenAI:
#Response: Python is a high-level, interpreted programming language known for its simplicity, readability, and versatility, making it popular for web development, data analysis, artificial intelligence, and more.

#Testing Gemini:
#Response: Python is a high-level, interpreted, general-purpose programming language known for its clear, readable syntax and wide use in fields such as web development, data science, artificial intelligence, and automation.

#Testing fallback:
#Trying OpenAI (primary)...
#Provider used: openai
#Response: Machine learning is a subset of artificial intelligence that enables computers to learn from data and improve their performance on specific tasks without explicit programming.

#Total cost: $0.000073
#Total requests: 3