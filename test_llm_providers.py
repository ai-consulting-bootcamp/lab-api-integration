from types import SimpleNamespace
from unittest.mock import Mock


def _create_providers(monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "test-openai-key")
    monkeypatch.setenv("COHERE_API_KEY", "test-cohere-key")
    monkeypatch.setenv("NEWS_API_KEY", "test-news-key")

    from llm_providers import LLMProviders

    providers = LLMProviders()
    providers._wait_cohere = Mock()
    return providers


def test_ask_cohere_uses_cohere_client(monkeypatch):
    providers = _create_providers(monkeypatch)
    providers.cohere_client.chat = Mock(
        return_value=SimpleNamespace(
            message=SimpleNamespace(
                content=[SimpleNamespace(text="Python is a programming language.")]
            )
        )
    )

    response = providers.ask_cohere("What is Python?")

    assert response == "Python is a programming language."
    providers.cohere_client.chat.assert_called_once_with(
        model="command-a-03-2025",
        messages=[{"role": "user", "content": "What is Python?"}],
    )
    assert providers.cost_tracker.requests[0]["provider"] == "cohere"


def test_openai_failure_falls_back_to_cohere(monkeypatch):
    providers = _create_providers(monkeypatch)
    providers.ask_openai = Mock(side_effect=RuntimeError("OpenAI unavailable"))
    providers.ask_cohere = Mock(return_value="Cohere response")

    result = providers.ask_with_fallback("prompt")

    assert result == {"provider": "cohere", "response": "Cohere response"}
    providers.ask_cohere.assert_called_once_with("prompt")
