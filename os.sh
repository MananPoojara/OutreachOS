#!/usr/bin/env bash
# OutreachOS: one command for everything. Run ./os.sh for help.
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")"
ROOT=$PWD
IMAGE=gosom/google-maps-scraper@sha256:f1ef44b07425902076271de82f26f8912cc63b03ac8f2934ec22ae600ff82cd0

help() { cat <<'H'
OutreachOS
  ./os.sh setup                    check tools and download the scraper
  ./os.sh dashboard                open the dashboard at http://127.0.0.1:8787
  ./os.sh agent ["what you want"]  start Codex as the planner with its sub-agents
  ./os.sh find "Toronto, Canada" [km]
                                   find agencies in OpenStreetMap, save them, read their websites
  ./os.sh trades "Sacramento"      add roofing and AC companies from California's licence list
  ./os.sh find-maps "design agencies in Perth, Australia" [depth]
                                   same with Google Maps (against Google's terms; see README)
  ./os.sh import FILE.csv          add companies from a CSV
  ./os.sh sites                    read websites of new companies
  ./os.sh today                    show who to call next
  ./os.sh stats                    show results
  ./os.sh export FILE.csv          save all leads for Google Sheets
  ./os.sh backup                   copy the database to data/backups
  ./os.sh test                     run the self-checks
Used by Codex: batch, save, mcp
H
}
py() { python3 -m outreach "$@"; }

cmd=${1:-help}; shift || true
case $cmd in
  setup)
    ok=1
    for tool in python3 docker codex; do
      if command -v "$tool" >/dev/null; then echo "ok       $tool"; else echo "MISSING  $tool"; ok=0; fi
    done
    python3 -c 'import sys; sys.exit(sys.version_info < (3, 11))' || { echo "MISSING  Python 3.11 or newer"; ok=0; }
    docker info >/dev/null 2>&1 || { echo "PROBLEM  Docker is not running, or you lack permission"; ok=0; }
    [ $ok = 1 ] || exit 1
    codex login status >/dev/null 2>&1 && echo "ok       Codex login" || echo "TO DO    Codex is not logged in. Run: codex login"
    docker pull -q "$IMAGE" >/dev/null && echo "ok       scraper"
    py stats >/dev/null && echo "ok       database"
    echo "Ready. Next: ./os.sh dashboard" ;;
  find) py find "$@"; py sites ;;
  trades) py trades "$@"; py sites ;;
  find-maps)
    query=${1:?Say what to find, for example: ./os.sh find-maps \"design agencies in Perth, Australia\"}
    echo "Note: Google's terms forbid copying Maps listings in bulk. Google may block this internet address."
    depth=${2:-1}
    [[ $depth =~ ^[1-9]$ ]] || { echo "Depth must be 1 to 9"; exit 1; }
    run=$ROOT/data/raw/$(date +%Y%m%d-%H%M%S); mkdir -p "$run"
    printf '%s\n' "$query" > "$run/query.txt"
    docker run --rm -e DISABLE_TELEMETRY=1 -v gmaps-playwright-cache:/opt -v "$run:/out" "$IMAGE" \
      -input /out/query.txt -results /out/results.csv -depth "$depth" -c 2 -exit-on-inactivity 3m \
      >"$run/scraper.log" 2>&1 || { echo "The search failed. See $run/scraper.log"; exit 1; }
    [ "$(wc -l < "$run/results.csv")" -gt 1 ] || { echo "No companies found. Try another city or wording, or wait 15 minutes."; exit 1; }
    py import "$run/results.csv"
    py sites ;;
  mcp)
    # Same path inside and outside the container, so file links Codex prints are real.
    jobs=$ROOT/data/mcp; mkdir -p "$jobs"
    exec docker run -i --rm -e DISABLE_TELEMETRY=1 -v gmaps-playwright-cache:/opt -v "$jobs:$jobs" \
      "$IMAGE" -mcp -data-folder "$jobs" ;;
  agent) exec codex "${@:-Use the outreach-os skill. Show me where we are and what to do next.}" ;;
  backup)
    mkdir -p data/backups; file=data/backups/outreach-$(date +%Y%m%d-%H%M%S).db
    python3 -c 'import sqlite3,sys; a=sqlite3.connect("data/outreach.db"); b=sqlite3.connect(sys.argv[1]); a.backup(b)' "$file"
    echo "Saved $file" ;;
  test) python3 -m unittest discover -s tests ;;
  import|sites|batch|save|today|stats|export|dashboard) py "$cmd" "$@" ;;
  help|-h|--help) help ;;
  *) echo "Unknown command: $cmd"; help; exit 1 ;;
esac
