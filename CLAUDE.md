# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

A small collection of standalone HTML/Canvas toy projects. Each file is fully self-contained — no build tools, no frameworks, no dependencies.

## Files

- **snake-game.html** — Classic Snake game on a 20×20 grid. Keyboard (arrows/WASD), swipe, and on-screen D-pad controls. Score tracking, game-over overlay, mobile-responsive.
- **galaxy.html** — Interactive 3D spiral galaxy visualization. 8,000 procedurally generated stars, click-drag to orbit, scroll to zoom, auto-rotate.
- **index.html** — AI 资讯日报 (AI News Digest). Daily curated AI news with weighted scoring and intelligent deduplication.
- **backend/** — Python pipeline for RSS fetching, dedup, scoring, and JSON export.

## How to Run

```
# Open toy projects directly in browser
open <file>.html

# AI News Digest — fetch & process
pip3 install -r backend/requirements.txt
python3 backend/main.py
open index.html

# Schedule daily automation
cp com.user.ai-digest.plist ~/Library/LaunchAgents/
launchctl load ~/Library/LaunchAgents/com.user.ai-digest.plist
```

## Architecture Patterns

### HTML/Canvas projects
- Single `.html` file with embedded `<style>` and `<script>`, no external imports.
- Canvas rendering via `CanvasRenderingContext2D`.
- Game loop: `setInterval` (snake-game) / `requestAnimationFrame` (galaxy).
- Touch and mouse input handled via DOM event listeners.

### AI News Digest
- **Backend**: Python pipeline in `backend/` — `config.py` (sources + weights), `fetcher.py` (RSS), `dedup.py` (intelligent dedup), `scorer.py` (weighted scoring), `storage.py` (SQLite + JSON export), `main.py` (orchestration).
- **Frontend**: `index.html` — standalone HTML/JS that loads JSON data from `data/latest.json`. No server needed.
- **Dedup**: 4-layer — URL dedup → TF-IDF title similarity → entity-based event clustering → evolution detection (new/duplicate/update/follow-up).
- **Scoring**: 5-dimension weighted (source authority 30%, ai relevance 25%, recency 20%, cross-coverage 15%, content depth 10%) → S/A/B/C grades.
- **Automation**: launchd plist included for daily 8AM runs.
