import csv
import io
import math
from typing import Dict, List, Optional

from pydantic import BaseModel, Field

from app.core.errors import AppError
from app.providers.base import TextProvider


def compute_variant_kpis(
    *,
    impressions: int,
    reach: int,
    clicks: int,
    conversions: int,
    engagements: int,
    spend: float,
    revenue: float,
) -> dict:
    ctr = round((clicks / impressions) * 100.0, 2) if impressions > 0 else 0.0
    cpc = round(spend / clicks, 2) if clicks > 0 else 0.0
    cpm = round((spend / impressions) * 1000.0, 2) if impressions > 0 else 0.0
    cpa = round(spend / conversions, 2) if conversions > 0 else 0.0
    conversion_rate = round((conversions / clicks) * 100.0, 2) if clicks > 0 else 0.0
    roas = round(revenue / spend, 2) if spend > 0 else 0.0
    roi = round(((revenue - spend) / spend) * 100.0, 2) if spend > 0 else 0.0
    return {
        "impressions": impressions,
        "reach": reach,
        "clicks": clicks,
        "conversions": conversions,
        "engagements": engagements,
        "spend": round(spend, 2),
        "revenue": round(revenue, 2),
        "ctr": ctr,
        "cpc": cpc,
        "cpm": cpm,
        "cpa": cpa,
        "conversion_rate": conversion_rate,
        "roas": roas,
        "roi": roi,
    }


def _norm_cdf(x: float) -> float:
    return 0.5 * (1.0 + math.erf(x / math.sqrt(2.0)))


def two_proportion_z_test(
    success_a: int,
    total_a: int,
    success_b: int,
    total_b: int,
    *,
    min_sample: int = 100,
) -> dict:
    if total_a < min_sample or total_b < min_sample:
        return {
            "sufficient_sample": False,
            "statistically_significant": False,
            "confidence_pct": 0.0,
            "p_value": 1.0,
            "winner": "inconclusive",
            "note": f"Insufficient sample size (need at least {min_sample} observations per variant).",
        }
    p_a = success_a / total_a
    p_b = success_b / total_b
    p_pool = (success_a + success_b) / (total_a + total_b)
    se = math.sqrt(max(1e-12, p_pool * (1.0 - p_pool) * (1.0 / total_a + 1.0 / total_b)))
    z = (p_b - p_a) / se
    p_value = round(2.0 * (1.0 - _norm_cdf(abs(z))), 4)
    confidence_pct = round((1.0 - p_value) * 100.0, 1)
    significant = p_value < 0.05
    if not significant:
        winner = "inconclusive"
    elif p_b > p_a:
        winner = "B"
    else:
        winner = "A"
    return {
        "sufficient_sample": True,
        "statistically_significant": significant,
        "confidence_pct": confidence_pct,
        "p_value": p_value,
        "winner": winner,
        "note": (
            f"Variant {winner} leads with {confidence_pct}% statistical confidence (p={p_value})."
            if significant
            else f"No statistically significant difference yet (p={p_value} >= 0.05)."
        ),
    }


def parse_performance_csv(csv_text: str) -> List[dict]:
    reader = csv.DictReader(io.StringIO(csv_text.strip()))
    rows: List[dict] = []
    for row in reader:
        variant = (row.get("variant") or row.get("Variant") or "").strip().upper()
        if variant not in ("A", "B"):
            raise AppError("INVALID_CSV", "CSV 'variant' column must be 'A' or 'B'.", status_code=400)
        rows.append(
            {
                "variant": variant,
                "impressions": max(0, int(float(row.get("impressions") or 0))),
                "reach": max(0, int(float(row.get("reach") or 0))),
                "clicks": max(0, int(float(row.get("clicks") or 0))),
                "conversions": max(0, int(float(row.get("conversions") or 0))),
                "engagements": max(0, int(float(row.get("engagements") or 0))),
                "spend": max(0.0, float(row.get("spend") or 0.0)),
                "revenue": max(0.0, float(row.get("revenue") or 0.0)),
                "data_source": "imported_csv",
            }
        )
    if not rows:
        raise AppError("EMPTY_CSV", "CSV contains no performance rows.", status_code=400)
    return rows


class ABAnalysisReport(BaseModel):
    performance_summary: str
    variant_comparison: str
    winning_recommendation: str
    supporting_reasons: List[str] = Field(default_factory=list)
    budget_optimization: List[str] = Field(default_factory=list)
    improvement_recommendations: List[str] = Field(default_factory=list)
    limitations: List[str] = Field(default_factory=list)


async def analyze_ab_experiment(
    provider: TextProvider,
    *,
    experiment: dict,
    kpis_a: dict,
    kpis_b: dict,
    ctr_test: dict,
    conv_test: dict,
) -> ABAnalysisReport:
    if provider.provider_name == "mock":
        winner_label = (
            f"Variant {ctr_test['winner']}"
            if ctr_test["statistically_significant"]
            else "Inconclusive — continue collecting data"
        )
        return ABAnalysisReport(
            performance_summary=(
                f"Variant A achieved {kpis_a['ctr']}% CTR (ROAS {kpis_a['roas']}x); "
                f"Variant B achieved {kpis_b['ctr']}% CTR (ROAS {kpis_b['roas']}x)."
            ),
            variant_comparison=ctr_test["note"],
            winning_recommendation=winner_label,
            supporting_reasons=[
                f"Variant A: {kpis_a['impressions']} impressions, {kpis_a['clicks']} clicks, {kpis_a['conversions']} conversions.",
                f"Variant B: {kpis_b['impressions']} impressions, {kpis_b['clicks']} clicks, {kpis_b['conversions']} conversions.",
            ],
            budget_optimization=[
                "Keep equal 50/50 split until statistical significance (p < 0.05) is reached."
                if not ctr_test["statistically_significant"]
                else f"Shift 70% of remaining budget toward {winner_label}."
            ],
            improvement_recommendations=[
                "Test a stronger visual contrast or shorter CTA in the next iteration.",
            ],
            limitations=[
                ctr_test["note"],
                "Results reflect only recorded/imported metrics supplied by the user.",
            ],
        )

    system_prompt = (
        "You are a performance marketing analyst. Analyze the A/B experiment strictly using the supplied KPIs "
        "and statistical test results. NEVER declare a statistically reliable winner if sufficient_sample is False "
        "or statistically_significant is False. Return strict JSON."
    )
    user_prompt = (
        f"Experiment: {experiment.get('name')} | Platform: {experiment.get('platform')}\n"
        f"Variant A KPIs: {kpis_a}\n"
        f"Variant B KPIs: {kpis_b}\n"
        f"CTR Significance Test: {ctr_test}\n"
        f"Conversion Significance Test: {conv_test}"
    )
    return await provider.generate_structured(system_prompt, user_prompt, ABAnalysisReport)

