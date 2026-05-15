"""Content processing and AI relevance analysis."""

import re

from config import AI_KEYWORDS


def compute_ai_relevance(title: str, summary: str, content: str) -> float:
    """Score how relevant an article is to AI (0.0 - 1.0)."""
    text = f"{title} {summary} {content}".lower()
    # Count keyword matches
    matched = set()
    for kw in AI_KEYWORDS:
        if re.search(r'\b' + re.escape(kw) + r'\b', text):
            matched.add(kw)
    # Score based on unique keyword matches, capped at 1.0
    score = min(len(matched) / 3.0, 1.0)
    # Bonus if AI keywords appear in title
    title_lower = title.lower()
    title_keywords = sum(1 for kw in AI_KEYWORDS if kw in title_lower)
    if title_keywords >= 2:
        score = min(score + 0.2, 1.0)
    elif title_keywords >= 1:
        score = min(score + 0.1, 1.0)
    return score


def compute_content_depth(summary: str, content: str) -> float:
    """Estimate content depth based on length and informativeness (0.0 - 1.0)."""
    text = content or summary
    word_count = len(text.split())
    if word_count < 30:
        return 0.2  # headline only
    elif word_count < 100:
        return 0.4  # brief
    elif word_count < 300:
        return 0.7  # normal article
    elif word_count < 800:
        return 0.9  # in-depth
    else:
        return 1.0  # comprehensive
