"""Command line used by os.sh and the Codex skills."""
import argparse
import csv
import json
import sys

from . import core, licences, places, server, sites

EXPORT = ["id", "niche", "company", "website", "country", "city", "phone", "email", "contact_name", "contact_role",
          "stage", "next_at", "fit_reason", "notes"]


def safe_cell(value):
    # Scraped text starting with these characters would run as a spreadsheet formula.
    text = str(value)
    return "'" + text if text[:1] in ("=", "+", "-", "@", "\t", "\r") else text


def main():
    p = argparse.ArgumentParser(prog="os.sh")
    sub = p.add_subparsers(dest="cmd", required=True)
    find = sub.add_parser("find")
    find.add_argument("place")
    find.add_argument("radius_km", nargs="?", type=int, choices=range(1, 51), default=20, metavar="KM")
    sub.add_parser("trades").add_argument("county")
    sub.add_parser("import").add_argument("csv")
    sub.add_parser("sites").add_argument("--limit", type=int, default=50)
    batch = sub.add_parser("batch")
    batch.add_argument("--limit", type=int, default=10)
    sub.add_parser("save", help="read a JSON list of agent answers from stdin")
    sub.add_parser("stats")
    sub.add_parser("today")
    sub.add_parser("export").add_argument("csv")
    sub.add_parser("dashboard").add_argument("--port", type=int, default=8787)
    a = p.parse_args()

    if a.cmd == "dashboard":
        return server.serve(a.port)
    if a.cmd == "find":
        out = places.find(a.place, a.radius_km)
    elif a.cmd == "trades":
        out = licences.find(a.county)
    elif a.cmd == "sites":
        out = sites.check_sites(a.limit)
    elif a.cmd == "save":
        items = json.load(sys.stdin)
        out = {"saved": [], "errors": []}
        for item in items if isinstance(items, list) else [items]:
            try:
                with core.connect() as db:
                    core.agent_save(db, item)
                out["saved"].append(item["id"])
            except (core.RuleError, AttributeError, TypeError) as err:
                out["errors"].append({"id": item.get("id") if isinstance(item, dict) else None, "error": str(err)})
    else:
        with core.connect() as db:
            if a.cmd == "import":
                out = core.import_csv(db, a.csv)
            elif a.cmd == "batch":
                out = core.agent_batch(db, a.limit)
            elif a.cmd == "today":
                out = [{k: x[k] for k in ("id", "company", "city", "phone", "open", "promised")}
                       for x in core.board(db) if x["step"] == "call"][:20]
            elif a.cmd == "stats":
                out = core.stats(db)
            else:
                rows = db.execute(f"SELECT {', '.join(EXPORT)} FROM leads ORDER BY id").fetchall()
                with open(a.csv, "w", newline="", encoding="utf-8") as f:
                    w = csv.writer(f)
                    w.writerow(EXPORT)
                    w.writerows([safe_cell(v) for v in r] for r in rows)
                out = {"exported": len(rows), "file": a.csv}
    print(json.dumps(out, indent=2, ensure_ascii=False))
    return 1 if out and isinstance(out, dict) and out.get("errors") else 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (core.RuleError, OSError, json.JSONDecodeError) as err:
        sys.exit(f"Error: {err}")
