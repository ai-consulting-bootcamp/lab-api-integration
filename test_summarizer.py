from unittest.mock import patch

import httpx
import llm_providers
from openai import APIConnectionError
from summarizer import summarize_with_fallback


def test_fallback_when_openai_connection_fails():
    fake_request = httpx.Request(
        "POST",
        "https://api.openai.com/v1/responses",
    )

    with patch(
        "summarizer.summarize_with_openai",
        side_effect=APIConnectionError(request=fake_request),
    ) as openai_mock:
        with patch(
            "summarizer.summarize_with_cohere",
            return_value="Backup summary.",
        ) as cohere_mock:
            result = summarize_with_fallback("Example news text.")

    assert result == "Backup summary."
    openai_mock.assert_called_once_with("Example news text.")
    cohere_mock.assert_called_once_with("Example news text.")


def test_session_cost_calculation():
    fake_records = [
        {
            "provider": "openai",
            "model": "gpt-4o-mini-2024-07-18",
            "input_tokens": 1_000_000,
            "output_tokens": 1_000_000,
        },
        {
            "provider": "cohere",
            "model": "command-a-plus-05-2026",
            "input_tokens": 100,
            "output_tokens": 50,
        },
    ]

    with patch.object(llm_providers, "usage_records", fake_records):
        cost = llm_providers.get_session_cost_usd()

    assert abs(cost - 0.75) < 0.000000001