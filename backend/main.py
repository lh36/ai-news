#!/usr/bin/env python3
"""AI News Digest — Main Pipeline.

Usage:
    python3 backend/main.py            # Run full pipeline
    python3 backend/main.py --fetch    # Fetch only
    python3 backend/main.py --dates    # List available digest dates
"""

import sys
from datetime import datetime, timezone

from fetcher import fetch_all
from dedup import DedupEngine
from scorer import score_all
from storage import export_daily_json, list_available_dates


def run_pipeline():
    """Run the full pipeline: fetch → dedup → score → export."""
    print(f"=== AI News Digest - {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')} ===")
    print()

    # Step 1: Fetch
    print("[1/4] Fetching RSS feeds...")
    articles = fetch_all()
    print(f"  Total fetched: {len(articles)} articles")
    print()

    if not articles:
        print("[WARN] No articles fetched. Skipping remaining steps.")
        return

    # Step 2: Dedup
    print("[2/4] Running deduplication...")
    engine = DedupEngine()
    deduped = engine.process(articles)
    print(f"  After dedup: {len(deduped)} articles (removed {len(articles) - len(deduped)})")
    print()

    # Step 3: Score
    print("[3/4] Scoring articles...")
    scored = score_all(deduped)
    grade_counts = {}
    for a in scored:
        g = a["grade"]
        grade_counts[g] = grade_counts.get(g, 0) + 1
    print(f"  Grade distribution: {dict(sorted(grade_counts.items()))}")
    print()

    # Step 4: Export
    print("[4/4] Exporting...")
    date_str = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    export_daily_json(scored, date_str)
    print()

    # Summary
    top = scored[:3]
    print("=== Top Stories ===")
    for a in top:
        print(f"  [{a['grade']}] {a['title']} ({a['source']})")
    print()
    print("Done.")


def main():
    if len(sys.argv) > 1:
        if sys.argv[1] == "--fetch":
            articles = fetch_all()
            print(f"\nFetched {len(articles)} articles")
        elif sys.argv[1] == "--dates":
            dates = list_available_dates()
            for d in dates:
                print(d)
        else:
            print(f"Unknown option: {sys.argv[1]}")
            print("Usage: python3 backend/main.py [--fetch|--dates]")
    else:
        run_pipeline()


if __name__ == "__main__":
    main()
