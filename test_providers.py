
import pytest

from llm_providers import CostTracker, LLMProviders


def test_cost_tracker_records_openai_request():
    tracker = CostTracker(daily_budget=1.00)

    cost = tracker.track_request(
        provider="openai",
        model="gpt-6-luna",
        input_tokens=1000,
        output_tokens=1000,
    )

    assert cost == pytest.approx(0.0006)

    summary = tracker.get_summary()

    assert summary["total_requests"] == 1
    assert summary["total_input_tokens"] == 1000
    assert summary["total_output_tokens"] == 1000
    assert summary["total_cost"] == pytest.approx(0.0006)


def test_cost_tracker_records_cohere_request():
    tracker = CostTracker(daily_budget=1.00)

    cost = tracker.track_request(
        provider="cohere",
        model="command-r-08-2024",
        input_tokens=1000,
        output_tokens=1000,
    )

    assert cost == pytest.approx(0.00075)
    assert tracker.get_summary()["total_requests"] == 1


def test_cost_tracker_accumulates_multiple_requests():
    tracker = CostTracker(daily_budget=1.00)

    tracker.track_request(
        "openai", "gpt-6-luna", 1000, 1000
    )
    tracker.track_request(
        "cohere", "command-r-08-2024", 1000, 1000
    )

    summary = tracker.get_summary()

    assert summary["total_requests"] == 2
    assert summary["total_cost"] == pytest.approx(0.00135)


def test_budget_check_passes_when_under_budget():
    tracker = CostTracker(daily_budget=1.00)

    tracker.track_request(
        "openai", "gpt-6-luna", 1000, 1000
    )

    # Should not raise an exception.
    tracker.check_budget()


def test_budget_check_raises_when_budget_is_reached():
    tracker = CostTracker(daily_budget=0.0005)

    tracker.track_request(
        "openai", "gpt-6-luna", 1000, 1000
    )

    with pytest.raises(RuntimeError, match="Daily budget"):
        tracker.check_budget()


def test_unknown_model_raises_error():
    tracker = CostTracker(daily_budget=1.00)

    with pytest.raises(ValueError, match="No pricing configured"):
        tracker.track_request(
            "unknown", "unknown-model", 1000, 1000
        )


def test_token_counting_returns_valid_result():
    token_count, estimated = LLMProviders.count_tokens(
        "This is a test sentence.",
        model="gpt-6-luna",
    )

    assert isinstance(token_count, int)
    assert token_count > 0
    assert isinstance(estimated, bool)

def test_daily_cost_persists_between_instances(tmp_path):
    """Today's costs should be restored after restarting the tracker."""

    usage_file = tmp_path / ".usage.json"

    # Simulate the first application run.
    first_tracker = CostTracker(
        daily_budget=1.00,
        storage_path=usage_file,
    )

    first_tracker.track_request(
        provider="openai",
        model="gpt-6-luna",
        input_tokens=1000,
        output_tokens=1000,
    )

    first_cost = first_tracker.total_cost

    # Simulate restarting the application.
    second_tracker = CostTracker(
        daily_budget=1.00,
        storage_path=usage_file,
    )

    assert second_tracker.total_cost == first_cost
    assert len(second_tracker.requests) == 1
    assert second_tracker.get_summary()["total_requests"] == 1
