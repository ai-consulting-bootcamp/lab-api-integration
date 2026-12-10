"""OpenAI and Cohere chat with fallback, rate limiting, and cost estimates."""
import time
from threading import Lock

import tiktoken
import cohere
from openai import OpenAI
from config import Config

# Production rates in USD per million tokens.
PRICING = {
    "gpt-4o-mini": {"input": 0.15, "output": 0.60},
    "gpt-4o": {"input": 2.50, "output": 10.00},
    "command-a-03-2025": {"input": 2.50, "output": 10.00},
}

class CostTracker:
    """Track API costs."""
    
    def __init__(self):
        self.total_cost = 0.0
        self.requests = []
        self._lock = Lock()
    
    def track_request(self, provider, model, input_tokens, output_tokens):
        """Track a single request."""
        pricing = PRICING.get(model, {"input": 3.0, "output": 15.0})
        input_cost = (input_tokens / 1_000_000) * pricing["input"]
        output_cost = (output_tokens / 1_000_000) * pricing["output"]
        cost = input_cost + output_cost
        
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
        with self._lock:
            total_input = sum(r["input_tokens"] for r in self.requests)
            total_output = sum(r["output_tokens"] for r in self.requests)
            total_cost = self.total_cost
            request_count = len(self.requests)
        
        return {
            "total_requests": request_count,
            "total_cost": total_cost,
            "total_input_tokens": total_input,
            "total_output_tokens": total_output,
            "average_cost": total_cost / max(request_count, 1)
        }
    
    def check_budget(self, daily_budget):
        """Check if we're within budget."""
        with self._lock:
            total_cost = self.total_cost
        if total_cost >= daily_budget:
            raise Exception(f"Daily budget of ${daily_budget:.2f} exceeded! Current: ${total_cost:.2f}")
        
        percent_used = (total_cost / daily_budget) * 100
        if percent_used >= 90:
            print(f"Warning: {percent_used:.1f}% of daily budget used")
 
def count_tokens(text, model="gpt-4o-mini"):
    """Count tokens in text."""
    try:
        encoding = tiktoken.encoding_for_model(model)
        return len(encoding.encode(text))
    except KeyError:
        # Fallback: estimate 4 characters per token
        return len(text) // 4


class LLMProviders:
    """Manage multiple LLM providers with fallback."""
    
    def __init__(self):
        self.openai_client = OpenAI(api_key=Config.OPENAI_API_KEY)
        self.cohere_client = cohere.ClientV2(api_key=Config.COHERE_API_KEY)
        self.cost_tracker = CostTracker()
        
        # Rate limiting
        self._openai_rate_lock = Lock()
        self._cohere_rate_lock = Lock()
        self.openai_last_call = 0
        self.cohere_last_call = 0
        self.openai_interval = 60.0 / Config.OPENAI_RPM
        self.cohere_interval = 60.0 / Config.COHERE_RPM
    
    def _wait_openai(self):
        """Rate limit OpenAI calls."""
        with self._openai_rate_lock:
            elapsed = time.monotonic() - self.openai_last_call
            if elapsed < self.openai_interval:
                time.sleep(self.openai_interval - elapsed)
            self.openai_last_call = time.monotonic()
    
    def _wait_cohere(self):
        """Rate limit Cohere calls."""
        with self._cohere_rate_lock:
            elapsed = time.monotonic() - self.cohere_last_call
            if elapsed < self.cohere_interval:
                time.sleep(self.cohere_interval - elapsed)
            self.cohere_last_call = time.monotonic()
    
    def ask_openai(self, prompt, model=None):
        """Ask OpenAI."""
        if model is None:
            model = Config.OPENAI_MODEL
        
        self._wait_openai()
        self.cost_tracker.check_budget(Config.DAILY_BUDGET)
        
        response = self.openai_client.chat.completions.create(
            model=model,
            messages=[{"role": "user", "content": prompt}]
        )
        
        output_text = response.choices[0].message.content
        usage = getattr(response, "usage", None)
        input_tokens = usage.prompt_tokens if usage else count_tokens(prompt, model)
        output_tokens = usage.completion_tokens if usage else count_tokens(output_text or "", model)
        self.cost_tracker.track_request("openai", model, input_tokens, output_tokens)
        if not output_text:
            raise RuntimeError("OpenAI returned no text")
        
        return output_text
    
    def ask_cohere(self, prompt, model=None):
        """Ask Cohere."""
        if model is None:
            model = Config.COHERE_MODEL
        
        self._wait_cohere()
        self.cost_tracker.check_budget(Config.DAILY_BUDGET)
        
        response = self.cohere_client.chat(
            model=model,
            max_tokens=1024,
            messages=[{"role": "user", "content": prompt}]
        )
        
        output_text = "".join(
            part.text for part in (response.message.content or []) if part.type == "text"
        )
        usage = getattr(response, "usage", None)
        billed_units = getattr(usage, "billed_units", None)
        input_tokens = getattr(billed_units, "input_tokens", None)
        output_tokens = getattr(billed_units, "output_tokens", None)
        if input_tokens is None:
            input_tokens = len(prompt) // 4
        if output_tokens is None:
            output_tokens = len(output_text) // 4
        self.cost_tracker.track_request("cohere", model, input_tokens, output_tokens)
        if not output_text:
            raise RuntimeError("Cohere returned no text")
        
        return output_text
    
    def ask_with_fallback(self, prompt, primary="openai"):
        """
        Ask with fallback to secondary provider.
        
        Args:
            prompt: Question to ask
            primary: Primary provider ("openai" or "cohere")
        
        Returns:
            Dictionary with provider used and response
        """
        try:
            if primary == "openai":
                print("Trying OpenAI (primary)...")
                response = self.ask_openai(prompt)
                return {"provider": "openai", "response": response}
            else:
                print("Trying Cohere (primary)...")
                response = self.ask_cohere(prompt)
                return {"provider": "cohere", "response": response}
        
        except Exception as e:
            print(f"Primary provider failed ({type(e).__name__})")
            print("Falling back to secondary provider...")
            
            try:
                if primary == "openai":
                    response = self.ask_cohere(prompt)
                    return {"provider": "cohere", "response": response}
                else:
                    response = self.ask_openai(prompt)
                    return {"provider": "openai", "response": response}
            
            except Exception as e2:
                print(f"Secondary provider also failed ({type(e2).__name__})")
                raise RuntimeError("All providers failed") from None


if __name__ == "__main__":
    providers = LLMProviders()
    
    # Test OpenAI
    print("Testing OpenAI:")
    response = providers.ask_openai("What is Python? Answer in one sentence.")
    print(f"Response: {response}\n")
    
    # Test Cohere
    print("Testing Cohere:")
    response = providers.ask_cohere("What is Python? Answer in one sentence.")
    print(f"Response: {response}\n")
    
    # Test fallback
    print("Testing fallback:")
    result = providers.ask_with_fallback("What is machine learning? Answer in one sentence.")
    print(f"Provider used: {result['provider']}")
    print(f"Response: {result['response']}\n")
    
    # Show cost summary
    summary = providers.cost_tracker.get_summary()
    print(f"Estimated production cost: ${summary['total_cost']:.4f}")
    print(f"Total requests: {summary['total_requests']}")
