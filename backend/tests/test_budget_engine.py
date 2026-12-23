import pytest

from app.services.budget_engine import compute_budget_plan


@pytest.mark.parametrize(
    ("platforms", "weights"),
    [
        (["Instagram", "Facebook", "Email"], None),
        (["Instagram", "LinkedIn", "X"], {"Instagram": 13, "LinkedIn": 19, "X": 68}),
        (["Email", "WhatsApp"], {"Email": 0, "WhatsApp": 0}),
    ],
)
def test_budget_allocations_sum_to_total(
    platforms: list[str], weights: dict[str, float] | None
) -> None:
    plan = compute_budget_plan(
        total_budget=12345.67,
        currency="INR",
        platforms=platforms,
        duration_days=30,
        custom_weights=weights,
    )

    assert sum(channel["percentage"] for channel in plan["channels"]) == pytest.approx(100)
    assert sum(channel["amount"] for channel in plan["channels"]) == pytest.approx(12345.67, abs=0.02)
    assert sum(phase["percentage"] for phase in plan["phases"]) == pytest.approx(100)
    assert all(channel["is_estimate"] for channel in plan["channels"])
    assert "not guaranteed" in plan["assumptions"].lower()
