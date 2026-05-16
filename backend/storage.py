"""Storage layer: SQLite persistence + JSON export."""

from __future__ import annotations
import json
import os
from datetime import datetime, timezone

from config import DATA_DIR, DB_PATH


def export_daily_json(articles: list[dict], date_str: str | None = None):
    """Export scored & deduplicated articles to JSON files."""
    if date_str is None:
        date_str = datetime.now(timezone.utc).strftime("%Y-%m-%d")

    os.makedirs(DATA_DIR, exist_ok=True)

    # Count grades
    grade_counts = {"S": 0, "A": 0, "B": 0, "C": 0}
    for a in articles:
        g = a.get("grade", "C")
        grade_counts[g] = grade_counts.get(g, 0) + 1

    # Strip internal fields for JSON output
    output = []
    for a in articles:
        output.append({
            "id": a["id"],
            "title": a["title"],
            "link": a["link"],
            "source": a["source"],
            "source_tier": a["source_tier"],
            "published": a["published"],
            "summary": a.get("summary", ""),
            "score": a["score"],
            "grade": a["grade"],
            "relation": a.get("relation", "new"),
            "event_id": a.get("event_id", ""),
            "cross_sources": a.get("cross_sources", []),
        })

    digest = {
        "date": date_str,
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "total_articles": len(output),
        "grade_counts": grade_counts,
        "articles": output,
    }

    # Write date-specific file
    daily_path = os.path.join(DATA_DIR, f"digest-{date_str}.json")
    with open(daily_path, "w", encoding="utf-8") as f:
        json.dump(digest, f, ensure_ascii=False, indent=2)
    print(f"  [OK] Exported {len(output)} articles to {daily_path}")

    # Write latest file
    latest_path = os.path.join(DATA_DIR, "latest.json")
    with open(latest_path, "w", encoding="utf-8") as f:
        json.dump(digest, f, ensure_ascii=False, indent=2)
    print(f"  [OK] Updated {latest_path}")

    # Update manifest
    export_manifest()


def export_manifest():
    """Scan data dir and write manifest.json with all available dates."""
    if not os.path.isdir(DATA_DIR):
        return
    dates = []
    for fname in os.listdir(DATA_DIR):
        if fname.startswith("digest-") and fname.endswith(".json"):
            dates.append(fname[7:-5])
    dates.sort(reverse=True)
    manifest = {"dates": dates}
    manifest_path = os.path.join(DATA_DIR, "manifest.json")
    with open(manifest_path, "w", encoding="utf-8") as f:
        json.dump(manifest, f, ensure_ascii=False)
    print(f"  [OK] Exported manifest ({len(dates)} dates) to {manifest_path}")


def list_available_dates() -> list[str]:
    """List all dates that have digest files."""
    if not os.path.isdir(DATA_DIR):
        return []
    dates = []
    for fname in os.listdir(DATA_DIR):
        if fname.startswith("digest-") and fname.endswith(".json"):
            dates.append(fname[7:-5])
    return sorted(dates, reverse=True)
