#!/bin/bash
# AI News Digest
#   bash digest.sh          — Run pipeline
#   bash digest.sh --serve  — Start local server

DIR="$(cd "$(dirname "$0")" && pwd)"

if [ "$1" = "--serve" ] || [ "$1" = "-s" ]; then
    echo "Starting server at http://localhost:8000"
    echo "Open http://localhost:8000 in your browser"
    cd "$DIR" && python3 -m http.server 8000
    exit
fi

cd "$DIR"
/usr/bin/python3 -u backend/main.py 2>&1
echo ""
echo "Done. Start server with: bash digest.sh --serve"
echo "Then open http://localhost:8000"
