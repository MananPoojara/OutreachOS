"""Rules and storage for OutreachOS. The CLI and the dashboard both go through this file."""
import csv
import json
import os
import re
import sqlite3
from contextlib import contextmanager
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import urlsplit
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

ROOT = Path(__file__).resolve().parent.parent
CONFIG = json.loads((ROOT / "config.json").read_text())

# What a person can record, and from which stages.
ACTIVE = ("ready", "talking", "interested", "design", "offer")
ACTIONS = {
    "keep": ("new", "rejected"),
    "skip": ("new", "ready"),
    "no_answer": ("ready", "talking", "interested"),
    "callback": ACTIVE,
    "asked_email": ACTIVE,
    "emailed": ACTIVE,
    "interested": ("ready", "talking"),
    "not_interested": ("ready", "talking", "interested"),
    "wrong_number": ("ready", "talking"),
    "design": ("interested",),
    "offer": ("interested", "design"),
    "won": ("offer",),
    "lost": ("interested", "design", "offer"),
    "do_not_contact": ("new",) + ACTIVE,
}
NEXT = {"keep": "ready", "skip": "rejected", "interested": "interested", "not_interested": "lost", "design": "design",
        "offer": "offer", "won": "won", "lost": "lost", "do_not_contact": "stopped"}
# Where each stage shows on the dashboard. A call planned for later moves to "waiting".
STEPS = {"new": "check", "ready": "call", "talking": "call", "interested": "interested", "design": "design",
         "offer": "deals", "won": "deals"}
CALLS = ("no_answer", "callback", "asked_email", "interested", "not_interested", "wrong_number")
TALKS = ("callback", "asked_email", "interested", "not_interested")
EDITABLE = {"website", "contact_name", "contact_role", "phone", "email", "tz", "notes", "opener", "email_subject", "email_body"}
DIAL = {"United States": "1", "Canada": "1", "Australia": "61", "New Zealand": "64"}
# Elsewhere a published address is not enough permission; see research/02-rules-payments.md.
COLD_EMAIL = {"United States"}
# Many businesses share these hosts, so they cannot identify a company.
SHARED_HOSTS = {"facebook.com", "instagram.com", "linkedin.com", "linktr.ee", "google.com",
                "business.site", "x.com", "twitter.com", "youtube.com",
                "tiktok.com", "behance.net", "yelp.com"}

SCHEMA = """
CREATE TABLE IF NOT EXISTS leads (
    id INTEGER PRIMARY KEY,
    company TEXT NOT NULL,
    website TEXT NOT NULL DEFAULT '',
    domain TEXT UNIQUE,
    place_id TEXT UNIQUE,
    country TEXT NOT NULL DEFAULT '',
    city TEXT NOT NULL DEFAULT '',
    tz TEXT NOT NULL DEFAULT '',
    phone TEXT NOT NULL DEFAULT '',
    email TEXT NOT NULL DEFAULT '',
    email_ok INTEGER NOT NULL DEFAULT 0,
    source TEXT NOT NULL DEFAULT '',
    evidence TEXT NOT NULL DEFAULT '',
    site_status TEXT NOT NULL DEFAULT '',
    fit_reason TEXT NOT NULL DEFAULT '',
    evidence_quote TEXT NOT NULL DEFAULT '',
    contact_name TEXT NOT NULL DEFAULT '',
    contact_role TEXT NOT NULL DEFAULT '',
    opener TEXT NOT NULL DEFAULT '',
    email_subject TEXT NOT NULL DEFAULT '',
    email_body TEXT NOT NULL DEFAULT '',
    stage TEXT NOT NULL DEFAULT 'new',
    next_at TEXT NOT NULL DEFAULT '',
    notes TEXT NOT NULL DEFAULT '',
    agent_tries INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL,
    niche TEXT NOT NULL DEFAULT 'agency'
);
CREATE TABLE IF NOT EXISTS events (
    id INTEGER PRIMARY KEY,
    lead_id INTEGER NOT NULL REFERENCES leads(id),
    kind TEXT NOT NULL,
    note TEXT NOT NULL DEFAULT '',
    before TEXT NOT NULL,
    at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS settings (key TEXT PRIMARY KEY, value TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS places (id INTEGER PRIMARY KEY, place TEXT NOT NULL UNIQUE COLLATE NOCASE, found INTEGER,
    niche TEXT NOT NULL DEFAULT 'agency');
CREATE TABLE IF NOT EXISTS activity (
    id INTEGER PRIMARY KEY, kind TEXT NOT NULL, text TEXT NOT NULL, status TEXT NOT NULL, at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS events_lead ON events(lead_id, kind);
"""


class RuleError(ValueError):
    """The request breaks an outreach rule; the message is shown to the user."""


@contextmanager
def connect():
    path = Path(os.environ.get("OUTREACH_DB") or ROOT / "data" / "outreach.db")
    path.parent.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(path, timeout=10, isolation_level=None)
    db.row_factory = sqlite3.Row
    try:
        db.execute("PRAGMA foreign_keys = ON")
        db.executescript(SCHEMA)
        # Take the write lock first so the agent and a person cannot overwrite each other.
        db.execute("BEGIN IMMEDIATE")
        for table in ("leads", "places"):  # databases made before there were two types of company
            if "niche" not in {r["name"] for r in db.execute(f"PRAGMA table_info({table})")}:
                db.execute(f"ALTER TABLE {table} ADD COLUMN niche TEXT NOT NULL DEFAULT 'agency'")
        yield db
        db.execute("COMMIT")
    except BaseException:
        if db.in_transaction:
            db.execute("ROLLBACK")
        raise
    finally:
        db.close()


def now():
    return datetime.now().isoformat(timespec="seconds")


def squash(text):
    return re.sub(r"\s+", " ", text or "").strip()


def clean_url(url):
    url = (url or "").strip()
    if url and "://" not in url:
        url = "https://" + url
    parts = urlsplit(url)
    return url if parts.scheme in ("http", "https") and parts.hostname else ""


def domain_of(url):
    host = (urlsplit(clean_url(url)).hostname or "").lower().removeprefix("www.")
    if not host or any(host == s or host.endswith("." + s) for s in SHARED_HOSTS):
        return None
    return host


def get(db, lead_id):
    row = db.execute("SELECT * FROM leads WHERE id = ?", (lead_id,)).fetchone()
    if not row:
        raise RuleError(f"Lead {lead_id} does not exist")
    return dict(row)


def phone_of(text, country=""):
    """Return +<country><number>, or '' when it is not clearly a phone number."""
    text = re.split(r"(?i)\s*(?:;|,|/|ext|x\d)", (text or "").strip())[0].replace("(0)", "")
    digits, code = re.sub(r"\D", "", text), DIAL.get(country, "")
    if text.startswith("+") or text.startswith("00"):
        digits = digits.removeprefix("00")
    elif code == "1" and len(digits) == 10:
        digits = "1" + digits
    elif code in ("61", "64") and digits.startswith("0"):
        digits = code + digits[1:]
    elif not (code and digits.startswith(code) and len(digits) > 9):
        return ""
    if digits.startswith("1") and not re.fullmatch(r"1[2-9]\d{2}[2-9]\d{6}", digits):
        return ""
    # 1300, 1800, 0800 and similar numbers usually cannot be reached from abroad.
    if digits.startswith("61") and not re.fullmatch(r"61[2-478]\d{8}", digits) or re.match(r"64[89]00", digits):
        return ""
    return "+" + digits if 9 <= len(digits) <= 15 else ""


def email_of(text):
    text = (text or "").strip()
    return text if re.fullmatch(r"[\w.+'-]+@[\w-]+(\.[\w-]+)*\.[A-Za-z]{2,}", text) else ""


def zone_of(name):
    try:
        return ZoneInfo(name) if name else None
    except (ZoneInfoNotFoundError, ValueError, OSError):
        return None


def add_lead(db, company, website="", place_id="", **extra):
    """Return the new id, or None when the company is already stored."""
    company = squash(company)
    if not company:
        raise RuleError("Company name is required")
    niche = extra.get("niche") or "agency"
    if niche not in CONFIG["niches"]:
        raise RuleError("The type must be one of: " + ", ".join(CONFIG["niches"]))
    website, country = clean_url(website), squash(extra.get("country"))
    domain, phone = domain_of(website), phone_of(extra.get("phone"), country)
    if phone and db.execute("SELECT 1 FROM leads WHERE phone = ?", (phone,)).fetchone():
        return None
    if not domain and not place_id and not phone and db.execute(
            "SELECT 1 FROM leads WHERE lower(company) = lower(?) AND lower(city) = lower(?)",
            (company, squash(extra.get("city")))).fetchone():
        return None
    tz = extra.get("tz") or ("Pacific/Auckland" if country == "New Zealand" else "")
    cur = db.execute(
        "INSERT OR IGNORE INTO leads (company, website, domain, place_id, country, city, tz, phone, source,"
        " evidence, contact_name, contact_role, created_at, niche) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
        (company, website, domain, place_id or None, country, squash(extra.get("city")), tz if zone_of(tz) else "",
         phone, squash(extra.get("source")), extra.get("evidence") or "", squash(extra.get("contact_name")),
         squash(extra.get("contact_role")), now(), niche))
    return cur.lastrowid if cur.rowcount else None


def import_csv(db, path):
    """Accept a Google Maps scraper CSV or a hand-made one with a `company` column."""
    added = skipped = 0
    csv.field_size_limit(10_000_000)
    with open(path, newline="", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        columns = reader.fieldnames or []
        if "company" not in columns and "title" not in columns:
            raise RuleError("The CSV needs a 'company' or 'title' column")
        for row in reader:
            company = row.get("company") or row.get("title") or ""
            if not company.strip() or "closed" in (row.get("status") or "").lower():
                skipped += 1
                continue
            country = row.get("country") or ""
            if not country and row.get("complete_address"):
                try:
                    country = json.loads(row["complete_address"]).get("country") or ""
                except (ValueError, AttributeError):
                    pass
            facts = [f"{label}: {row[key]}" for key, label in (
                ("category", "Category"), ("review_rating", "Google rating"),
                ("review_count", "Google reviews"), ("descriptions", "Description"))
                if row.get(key)]
            new_id = add_lead(
                db, company, row.get("website"), row.get("place_id"), country=country,
                city=row.get("city"), phone=row.get("phone"), tz=row.get("timezone"), source=row.get("source") or Path(path).name,
                evidence="\n".join(facts), contact_name=row.get("contact_name"),
                contact_role=row.get("contact_role"), niche=(row.get("type") or "").strip().lower())
            added, skipped = added + bool(new_id), skipped + (not new_id)
    return {"added": added, "skipped": skipped}


def text_problems(text, words):
    count, problems = len(text.split()), []
    if not words[0] <= count <= words[1]:
        problems.append(f"{count} words; it should be {words[0]}-{words[1]}")
    if re.search(r"https?:|www\.|\b[\w-]+\.(com|dev|io|net|org|co|app|in)\b", text, re.I):
        problems.append("Contains a link")
    if re.search(r"[\[\]{}]", text):
        problems.append("Has an unfilled placeholder")
    problems += [f"Uses the banned phrase '{p}'" for p in CONFIG["banned_phrases"]
                 if re.search(rf"(?<!\w){re.escape(p)}(?!\w)", text, re.I)]
    return problems


def require_quote(lead, quote):
    """An agent may only state facts that appear word for word in the stored evidence."""
    # Text before "[Home " is our own licence and site-check note, not the company's words.
    notes, home, words = lead["evidence"].partition("[Home ")
    if len(squash(quote)) < 8 or squash(quote).lower() not in squash(words if home else notes).lower():
        raise RuleError("evidence_quote must be copied word for word from this lead's evidence")


def update(db, lead_id, fields):
    lead, unknown = get(db, lead_id), set(fields) - EDITABLE
    if unknown:
        raise RuleError(f"Cannot edit: {', '.join(sorted(unknown))}")
    if any(not isinstance(v, str) for v in fields.values()):
        raise RuleError("Values must be text")
    fields = {k: v.strip() for k, v in fields.items()}
    if fields.get("phone"):
        fields["phone"] = phone_of(fields["phone"], lead["country"])
        if not fields["phone"]:
            raise RuleError("That phone number does not look right. Start with + and the country code.")
        if db.execute("SELECT 1 FROM leads WHERE phone = ? AND id != ?", (fields["phone"], lead_id)).fetchone():
            raise RuleError("Another company in your list already has this number")
    if fields.get("website", lead["website"]) != lead["website"]:
        url = clean_url(fields["website"])
        if fields["website"] and not url:
            raise RuleError("That website address does not look right")
        if domain_of(url) and db.execute("SELECT 1 FROM leads WHERE domain = ? AND id != ?",
                                         (domain_of(url), lead_id)).fetchone():
            raise RuleError("Another company in your list already has this website")
        fields |= {"website": url, "domain": domain_of(url)}
        if lead["stage"] == "new":  # read the new site, and forget what the old one said
            fields |= {"site_status": "", "agent_tries": 0,
                       "evidence": re.split(r"\[(?:Site check\]|Home )", lead["evidence"])[0].strip()}
    if fields.get("email") and not email_of(fields["email"]):
        raise RuleError("That email address does not look right")
    if fields.get("tz") and not zone_of(fields["tz"]):
        raise RuleError("Unknown time zone")
    if fields.get("email", lead["email"]).lower() != lead["email"].lower():
        fields["email_ok"] = 0  # permission belongs to the address they gave us
    if fields:
        db.execute(f"UPDATE leads SET {', '.join(k + ' = ?' for k in fields)} WHERE id = ?",
                   (*fields.values(), lead_id))
    return get(db, lead_id)


def get_setting(db, key, default=""):
    row = db.execute("SELECT value FROM settings WHERE key = ?", (key,)).fetchone()
    return row[0] if row else default


def set_setting(db, key, value):
    db.execute("INSERT OR REPLACE INTO settings VALUES (?, ?)", (key, value))


def utc(moment):
    return moment.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def office_open(tz, moment=None):
    """Return (open now, next opening in UTC). None means the time zone is unknown."""
    zone = zone_of(tz)
    if not zone:
        return None, ""
    # shortcut: public holidays are not known; add a calendar if calls land on them often.
    start, end = CONFIG["call_hours"]
    here = (moment or datetime.now(timezone.utc)).astimezone(zone)
    if here.weekday() < 5 and start <= here.hour < end:
        return True, ""
    day = here if here.hour < start else here + timedelta(days=1)
    while day.weekday() > 4:
        day += timedelta(days=1)
    return False, utc(day.replace(hour=start, minute=0, second=0, microsecond=0))


def workday(lead, days, hour):
    """A time some working days ahead on the company's own clock, in UTC."""
    day = datetime.now(timezone.utc).astimezone(zone_of(lead["tz"]) or None)
    while days:
        day += timedelta(days=1)
        days -= day.weekday() < 5
    return utc(day.replace(hour=hour, minute=0, second=0, microsecond=0))


def email_block(db, lead):
    """Why this person may not be emailed yet, or ''."""
    if lead["stage"] not in ACTIVE:
        return "This lead is not active."
    if not get_setting(db, "me_name") or not get_setting(db, "me_address"):
        return "Fill in Your details first. The law asks for your name and postal address in the email."
    if not lead["email"]:
        return "No email address yet. Ask for it on the call."
    if not lead["email_ok"] and lead["country"] not in COLD_EMAIL:
        return f"In {lead['country'] or 'this country'}, email only after they ask for it. Call first."
    return ""


def act(db, lead_id, kind, note="", when="", email=""):
    """Record what a person did. Nothing here contacts anyone."""
    lead = get(db, lead_id)
    if lead["stage"] not in ACTIONS.get(kind, ()):
        raise RuleError("That step does not fit where this lead is now")
    note, change = squash(note)[:1000], {}
    if kind in NEXT:
        change = {"stage": NEXT[kind], "next_at": ""}
    if kind == "no_answer":
        tries = db.execute("SELECT count(*) FROM events WHERE lead_id = ? AND kind = 'no_answer' AND id >"
                           " (SELECT coalesce(max(id), 0) FROM events WHERE lead_id = ? AND kind IN"
                           " ('callback','asked_email','interested'))", (lead_id, lead_id)).fetchone()[0] + 1
        if tries >= CONFIG["max_no_answer"] and lead["stage"] == "ready":
            change = {"stage": "lost", "next_at": ""}
        else:
            # Try the other half of the day next time.
            here = datetime.now(timezone.utc).astimezone(zone_of(lead["tz"]) or None)
            change = {"next_at": workday(lead, 1, 10 if here.hour >= 13 else 15)}
    elif kind == "callback":
        zone = zone_of(lead["tz"])
        if not zone:
            raise RuleError("Choose their time zone first")
        try:
            at = datetime.fromisoformat(when)
        except ValueError:
            raise RuleError("Choose the day and time they asked for") from None
        at = at.replace(tzinfo=zone)
        if at <= datetime.now(timezone.utc):
            raise RuleError("That time has already passed there")
        change = {"next_at": utc(at)}
    elif kind == "asked_email":
        address = email_of(email)
        if not address:
            raise RuleError("Type the email address they gave you")
        change = {"email": address, "email_ok": 1, "next_at": utc(datetime.now(timezone.utc))}
    elif kind == "emailed":
        why = email_block(db, lead)
        if why:
            raise RuleError(why)
        change = {"next_at": workday(lead, CONFIG["call_after_email_days"], 11)}
    elif kind == "wrong_number":
        change = {"phone": "", "next_at": ""}
    if kind in ("callback", "asked_email", "emailed") and lead["stage"] == "ready":
        change["stage"] = "talking"
    before = {k: lead[k] for k in change}
    db.execute(f"UPDATE leads SET {', '.join(k + ' = ?' for k in change)} WHERE id = ?", (*change.values(), lead_id))
    db.execute("INSERT INTO events (lead_id, kind, note, before, at) VALUES (?,?,?,?,?)",
               (lead_id, kind, note, json.dumps(before), now()))
    return get(db, lead_id)


def undo(db, lead_id):
    event = db.execute("SELECT * FROM events WHERE lead_id = ? ORDER BY id DESC LIMIT 1", (lead_id,)).fetchone()
    if not event:
        raise RuleError("Nothing to undo")
    before = json.loads(event["before"])
    db.execute(f"UPDATE leads SET {', '.join(k + ' = ?' for k in before)} WHERE id = ?", (*before.values(), lead_id))
    db.execute("DELETE FROM events WHERE id = ?", (event["id"],))
    return get(db, lead_id)


def view(db, lead, moment=None):
    """One lead as the dashboard shows it."""
    is_open, opens = office_open(lead["tz"], moment)
    first = lead["contact_name"].split(" ")[0]
    history = [dict(r) for r in db.execute("SELECT kind, note, at FROM events WHERE lead_id = ? ORDER BY id DESC",
                                           (lead["id"],))]
    clock, last = moment or datetime.now(timezone.utc), history[0]["kind"] if history else ""
    due = bool(lead["next_at"]) and lead["next_at"] <= utc(clock)
    step = STEPS.get(lead["stage"], "closed")
    if step == "call" and lead["next_at"] and not due:
        step = "waiting"
    # A promised call comes first even outside office hours, but not in the middle of the night days later.
    promised = due and (last == "asked_email" or is_open
                        or last == "callback" and lead["next_at"] > utc(clock - timedelta(hours=2)))
    name, address = get_setting(db, "me_name"), get_setting(db, "me_address")
    fill = lambda text: text.replace("{company}", lead["company"]).replace("{me}", name or "(your name)")
    script, mail = CONFIG["niches"][lead["niche"]]["call_script"], CONFIG["niches"][lead["niche"]]["email"]
    out = {k: v for k, v in lead.items() if k not in ("evidence", "domain", "place_id", "agent_tries")}
    checked = lead["evidence"].partition("[Home ")[0].partition("[Site check]\n")[2].split("\n")
    return {**out, "checks": [c for c in checked if c], "history": history, "step": step, "due": due,
            "about": lead["evidence"].partition("[Home ")[2].partition("]\n")[2][:900] if step == "check" else "", "promised": bool(promised),
            "open": is_open, "opens": opens, "email_block": email_block(db, lead),
            "say": [fill(script["hello"]), lead["opener"] or fill(script["opener"]), fill(script["ask"])],
            "mail_subject": lead["email_subject"] or fill(mail["subject"]),
            "mail_body": f"Hi {first or 'there'},\n\n" + ("Thanks for talking with me on the phone. " if any(h["kind"] == "asked_email" for h in history) else "")
                         + (lead["email_body"] or fill(mail["body"])),
            "mail_end": f"{name}\n{address}\n\n{CONFIG['opt_out']}"}


def board(db, moment=None):
    """Every lead, best one to call first."""
    def order(x):
        if x["step"] == "waiting":
            return (0, x["next_at"])
        if x["step"] != "call":
            return (0 if x["due"] or x["step"] == "check" and x["phone"] else 1, "", -x["id"])
        place = 0 if x["promised"] else 4 if not x["phone"] else {True: 1, False: 2, None: 3}[x["open"]]
        return (place, x["opens"], x["id"])
    leads = [view(db, dict(r), moment) for r in db.execute("SELECT * FROM leads")]
    return sorted(leads, key=lambda x: (x["step"], *order(x)))


def stats(db):
    def leads_with(*kinds):
        return db.execute(f"SELECT count(DISTINCT lead_id) FROM events WHERE kind IN ({','.join('?' * len(kinds))})",
                          kinds).fetchone()[0]
    def count(kinds, since=""):
        return db.execute(f"SELECT count(*) FROM events WHERE kind IN ({','.join('?' * len(kinds))}) AND at >= ?",
                          (*kinds, since)).fetchone()[0]
    stages = {r[0]: r[1] for r in db.execute("SELECT stage, count(*) FROM leads GROUP BY stage")}
    today, target = date.today().isoformat(), CONFIG["review_calls_per_type"]
    types = []
    for key, niche in CONFIG["niches"].items():
        n = lambda kinds: db.execute(
            f"SELECT count(DISTINCT lead_id) FROM events JOIN leads ON leads.id = lead_id WHERE niche = ?"
            f" AND kind IN ({','.join('?' * len(kinds))})", (key, *kinds)).fetchone()[0]
        types.append({"label": niche["label"], "called": n(CALLS), "interested": n(("interested",))})
    left = [f"{target - t['called']} more for {t['label']}" for t in types if t["called"] < target]
    best, second = sorted(types, key=lambda t: -t["interested"] / max(t["called"], 1))[:2]
    if left:
        advice = f"Too early to judge. Calls to make: {', '.join(left)}."
    elif best["interested"] < 3:
        advice = "Fewer than 3 companies are interested in each type. Change the offer."
    elif best["interested"] - second["interested"] < 3:
        advice = "Both types do about the same. Keep calling both."
    else:
        advice = f"{best['label']} does better: {best['interested']} of {best['called']} are interested. Call more of them."
    return {"today": {"calls": count(CALLS, today), "talks": count(TALKS, today),
                      "interested": count(("interested",), today), "emails": count(("emailed",), today)},
            "types": types, "companies": {"called": leads_with(*CALLS), "talked": leads_with(*TALKS), "emailed": leads_with("emailed"),
                          "interested": leads_with("interested"), "design": leads_with("design"), "offer": leads_with("offer"),
                          "won": leads_with("won")},
            "stages": stages, "total": sum(stages.values()), "advice": advice}


def agent_batch(db, limit=10):
    """Small batches of facts for an agent to judge. A lead nobody can reach is not worth the plan."""
    return [dict(r) for r in db.execute(
        "SELECT id, niche AS type, company, website, country, contact_name, contact_role, evidence FROM leads WHERE stage = 'new'"
        " AND site_status = 'ok' AND phone != '' AND agent_tries < 2 ORDER BY id LIMIT ?",
        (min(limit, 15),))]


def agent_save(db, item):
    """Save one agent answer: a decision for a new lead, or better words for an active one."""
    lead, words = get(db, item.get("id")), {}
    if "decision" in item:
        if lead["stage"] != "new" or item["decision"] not in ("qualified", "rejected"):
            raise RuleError("decision must be qualified or rejected, for a new lead")
        if not squash(item.get("fit_reason")):
            raise RuleError("fit_reason is required")
    elif lead["stage"] not in ACTIVE:
        raise RuleError("Words can only be changed for an active lead")
    if item.get("decision") != "rejected":
        require_quote(lead, item.get("evidence_quote"))
        words = {k: (item.get(k) or "").strip() for k in ("opener", "email_subject", "email_body")}
        problems = [f"{k}: {p}" for k, v in words.items() for p in text_problems(v, CONFIG["words"][k])]
        if problems:
            raise RuleError("; ".join(problems))
        words["evidence_quote"] = squash(item["evidence_quote"])
    if "decision" in item:
        name = squash(item.get("contact_name"))
        if name and name.lower() not in squash(lead["evidence"]).lower():
            raise RuleError("contact_name does not appear in the evidence")
        words |= {"fit_reason": squash(item["fit_reason"]),
                  "stage": "ready" if item["decision"] == "qualified" else "rejected"}
        if name and not lead["contact_name"]:
            words |= {"contact_name": name, "contact_role": squash(item.get("contact_role"))}
    db.execute(f"UPDATE leads SET {', '.join(k + ' = ?' for k in words)} WHERE id = ?", (*words.values(), lead["id"]))
    return get(db, lead["id"])
