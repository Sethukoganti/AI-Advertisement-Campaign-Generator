from typing import Dict, List


DEFAULT_CHANNEL_WEIGHTS: Dict[str, float] = {
    "Instagram": 34.0,
    "Facebook": 22.0,
    "WhatsApp": 14.0,
    "LinkedIn": 15.0,
    "Email": 10.0,
    "X": 5.0,
}

# Approximate CPC ranges in INR for conservative planning estimates
CPC_BENCHMARKS_INR: Dict[str, tuple[float, float]] = {
    "Instagram": (8.0, 18.0),
    "Facebook": (6.0, 15.0),
    "LinkedIn": (28.0, 65.0),
    "X": (10.0, 24.0),
    "Email": (1.5, 4.0),
    "WhatsApp": (2.0, 6.0),
}

CURRENCY_TO_INR = {"INR": 1.0, "USD": 83.0, "EUR": 90.0, "GBP": 105.0}


def compute_budget_plan(
    total_budget: float,
    currency: str,
    platforms: List[str],
    duration_days: int,
    custom_weights: Dict[str, float] | None = None,
) -> dict:
    """Deterministic Python budget allocator. Weights always normalize to 100.0%."""
    active = platforms or ["Instagram", "Facebook", "Email"]
    raw_weights = {}
    for ch in active:
        if custom_weights and ch in custom_weights:
            raw_weights[ch] = max(0.0, float(custom_weights[ch]))
        else:
            raw_weights[ch] = DEFAULT_CHANNEL_WEIGHTS.get(ch, 15.0)

    total_w = sum(raw_weights.values()) or float(len(active))
    norm_pcts: Dict[str, float] = {}
    running = 0.0
    keys = list(raw_weights.keys())
    for idx, ch in enumerate(keys):
        if idx == len(keys) - 1:
            pct = round(100.0 - running, 2)
        else:
            pct = round((raw_weights[ch] / total_w) * 100.0, 2)
            running += pct
        norm_pcts[ch] = pct

    fx = CURRENCY_TO_INR.get(currency.upper(), 1.0)
    channel_rows = []
    total_clicks_low = 0
    total_clicks_high = 0

    for ch in keys:
        pct = norm_pcts[ch]
        amount = round(total_budget * (pct / 100.0), 2)
        amount_inr = amount * fx
        cpc_low, cpc_high = CPC_BENCHMARKS_INR.get(ch, (10.0, 25.0))
        clicks_low = int(amount_inr / cpc_high) if amount_inr > 0 else 0
        clicks_high = int(amount_inr / cpc_low) if amount_inr > 0 else 0
        total_clicks_low += clicks_low
        total_clicks_high += clicks_high
        channel_rows.append(
            {
                "channel": ch,
                "percentage": pct,
                "amount": amount,
                "estimated_clicks_range": [clicks_low, clicks_high],
                "is_estimate": True,
            }
        )

    phases = [
        {"phase": "Launch & Teaser (25%)", "percentage": 25.0, "amount": round(total_budget * 0.25, 2)},
        {"phase": "Core Momentum (50%)", "percentage": 50.0, "amount": round(total_budget * 0.50, 2)},
        {"phase": "Retargeting & Close (25%)", "percentage": 25.0, "amount": round(total_budget * 0.25, 2)},
    ]

    return {
        "total_budget": round(total_budget, 2),
        "currency": currency,
        "duration_days": duration_days,
        "daily_average": round(total_budget / max(duration_days, 1), 2),
        "channels": channel_rows,
        "phases": phases,
        "estimated_total_clicks_range": [total_clicks_low, total_clicks_high],
        "estimated_reach_range": [total_clicks_low * 18, total_clicks_high * 28],
        "is_estimate": True,
        "assumptions": (
            "Planning estimates only (not guaranteed results). Based on conservative category CPC "
            "benchmarks and an assumed 3.5%–5.5% click-through rate."
        ),
    }
