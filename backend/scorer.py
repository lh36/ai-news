"""Weighted scoring system.

Multi-dimension scoring:
  - source_authority (25%)
  - recency (20%)
  - cross_coverage (20%)
  - ai_relevance (20%)
  - content_depth (15%)

Final score 0-100, mapped to S/A/B/C grades.
"""

from __future__ import annotations
from datetime import datetime, timezone

from config import SCORE_WEIGHTS, GRADE_THRESHOLDS, RECENCY_PEAK_HOURS, RECENCY_DECAY_HOURS
from processor import compute_ai_relevance, compute_content_depth


def score_source_authority(base_weight: int) -> float:
    """Normalize source authority to 0-1."""
    return base_weight / 100.0


def score_recency(published_ts: float) -> float:
    """Score recency: peak at <6h, decays to 0 over 48h."""
    now = datetime.now(timezone.utc).timestamp()
    hours_ago = (now - published_ts) / 3600
    if hours_ago < 0:
        return 1.0  # future = peak
    if hours_ago <= RECENCY_PEAK_HOURS:
        return 1.0
    decay = 1.0 - (hours_ago - RECENCY_PEAK_HOURS) / (RECENCY_DECAY_HOURS - RECENCY_PEAK_HOURS)
    return max(decay, 0.0)


def score_cross_coverage(cross_sources: list | None) -> float:
    """Score based on how many sources cover the same event."""
    if not cross_sources:
        return 0.0
    count = len(set(cross_sources))
    if count >= 6:
        return 1.0
    if count >= 4:
        return 0.9
    if count >= 3:
        return 0.75
    if count >= 2:
        return 0.5
    return 0.0


def _get_grade(score: float) -> str:
    """Map numeric score to letter grade."""
    for grade, threshold in GRADE_THRESHOLDS:
        if score >= threshold:
            return grade
    return "C"


def score_article(article: dict) -> dict:
    """Compute final score and grade for a single article."""
    s_authority = score_source_authority(article["base_weight"])
    s_recency = score_recency(article["published_ts"])
    s_cross = score_cross_coverage(article.get("cross_sources"))
    s_relevance = compute_ai_relevance(article["title"], article.get("summary", ""), article.get("content", ""))
    s_depth = compute_content_depth(article.get("summary", ""), article.get("content", ""))

    score = (
        s_authority * SCORE_WEIGHTS["source_authority"]
        + s_recency * SCORE_WEIGHTS["recency"]
        + s_cross * SCORE_WEIGHTS["cross_coverage"]
        + s_relevance * SCORE_WEIGHTS["ai_relevance"]
        + s_depth * SCORE_WEIGHTS["content_depth"]
    )

    # Scale to 0-100
    score = round(score * 100, 1)

    return {
        **article,
        "score": score,
        "grade": _get_grade(score),
        "score_breakdown": {
            "source_authority": round(s_authority * 100, 1),
            "recency": round(s_recency * 100, 1),
            "cross_coverage": round(s_cross * 100, 1),
            "ai_relevance": round(s_relevance * 100, 1),
            "content_depth": round(s_depth * 100, 1),
        },
    }


def score_all(articles: list[dict]) -> list[dict]:
    """Score all articles and sort by score descending."""
    scored = [score_article(a) for a in articles]
    scored.sort(key=lambda a: a["score"], reverse=True)
    return scored
