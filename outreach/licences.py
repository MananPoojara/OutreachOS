"""Find roofing and AC companies in California's official licence list (free, with phone numbers)."""
import http.cookiejar
import io
import re
import urllib.parse
import urllib.request
import zipfile
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from html import unescape

from . import core, sites

URL = "https://www.cslb.ca.gov/onlineservices/dataportal/ListByCounty"
AGENT = {"User-Agent": "Mozilla/5.0 (compatible; licence-list-reader/1.0)"}
TRADES = {"C-39": "Roofing", "C-20": "Heating and air conditioning"}
BATCH = 20
# The numbers are the state's own.
COUNTIES = {"Alameda": 1, "Contra Costa": 7, "Fresno": 10, "Kern": 15, "Los Angeles": 19, "Orange": 30, "Placer": 31,
            "Riverside": 33, "Sacramento": 34, "San Bernardino": 36, "San Diego": 37, "San Francisco": 38,
            "San Joaquin": 39, "San Mateo": 41, "Santa Clara": 43, "Sonoma": 49, "Stanislaus": 50, "Ventura": 56}
# Many licence holders are general builders. The name is the only sign that this is their main work.
NAME = re.compile(r"\b(roof\w*|heat\w*|cool\w*|air|hvac|a ?/? ?c|refrigeration|mechanical|comfort|climate|furnace)\b", re.I)
SUFFIX = re.compile(r"[\s,]+(inc|llc|corp|corporation|incorporated|co|company|ltd|lp)\.?$", re.I)
CELL = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"


def county_of(place):
    name = core.squash(place).lower().removesuffix(" county")
    for county in COUNTIES:
        if county.lower() == name:
            return county
    raise core.RuleError("Choose a California county: " + ", ".join(COUNTIES))


def download(county, trade):
    web = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
    try:
        page = web.open(urllib.request.Request(URL, headers=AGENT), timeout=60).read().decode("utf-8", "replace")
        form = {}
        for tag in re.findall(r"<input[^>]*type=\"hidden\"[^>]*>", page):
            name, value = re.search(r'name="([^"]*)"', tag), re.search(r'value="([^"]*)"', tag)
            if name:
                form[unescape(name[1])] = unescape(value[1]) if value else ""
        form |= {"__EVENTTARGET": "ctl00$MainContent$btnSearch", "ctl00$MainContent$lbClassification": trade,
                 "ctl00$MainContent$lbCounty": str(COUNTIES[county])}
        body = urllib.parse.urlencode(form).encode()
        return web.open(urllib.request.Request(URL, body, AGENT), timeout=120).read(30_000_000)
    except OSError as err:
        raise core.RuleError(f"The California licence list did not open ({err}). Try again later.") from err


def parse(xlsx):
    """Yield one dict per row of the state's Excel file."""
    try:
        with zipfile.ZipFile(io.BytesIO(xlsx)) as z:
            texts = ["".join(t.text or "" for t in s.iter(CELL + "t"))
                     for s in ET.fromstring(z.read("xl/sharedStrings.xml")).iter(CELL + "si")]
            sheet = ET.fromstring(z.read("xl/worksheets/sheet.xml"))
    except (zipfile.BadZipFile, KeyError, ET.ParseError) as err:
        raise core.RuleError("The California licence list changed its format, so it could not be read.") from err
    head = None
    for row in sheet.iter(CELL + "row"):
        cells = {}
        for c in row.iter(CELL + "c"):
            v = c.findtext(CELL + "v") or ""
            cells[re.sub(r"\d", "", c.get("r", ""))] = texts[int(v)] if c.get("t") == "s" and v else v
        if head is None:
            head = cells
            if not {"LicenseNumber", "BusinessType", "BusinessName", "PhoneNumber", "IssueDate"} <= set(head.values()):
                raise core.RuleError("The California licence list changed its columns, so it could not be read.")
        else:
            yield {name: cells.get(col, "").strip() for col, name in head.items()}


def tidy(name):
    """'GERDES HEATING & AIR CONDITIONING LLC' is hard to read out loud."""
    while SUFFIX.search(name):
        name = SUFFIX.sub("", name)
    return " ".join(w if re.fullmatch(r"[^AEIOUY]+|AC|HVAC|AAA|A\+", w) else w.capitalize() for w in name.split())


def keep(row, year=None):
    """An active company, not one person, licensed for three years or more, and clearly in this trade."""
    issued = row["IssueDate"][-4:]
    return (row["BusinessType"] in ("Corporation", "Limited Liability", "Partnership") and row.get("Status") == "CLEAR"
            and issued.isdigit() and int(issued) <= (year or date.today().year) - 3 and bool(NAME.search(row["BusinessName"])))


def guesses(name):
    words = [w for w in re.findall(r"[a-z0-9]+", re.sub(r"[.,']", "", name.lower()).replace("&", " and ")) if w != "the"]
    joined, short = "".join(words), "".join(w for w in words if w != "and")
    return list(dict.fromkeys(f"https://{n}{end}" for n in (joined, short) for end in (".com", "inc.com", ".net")))


def website_of(name, phone):
    """Try likely addresses. Only a page showing the licensed phone number counts as theirs."""
    for url in guesses(name):
        if phone in {core.phone_of(p, "United States") for p in sites.read_site(url)[2]}:
            return url
    return ""


def find(place):
    """Add the next few companies of one county. 'done' is True when the county has no more."""
    county, rows = county_of(place), {}
    for trade, label in TRADES.items():
        for r in filter(keep, parse(download(county, trade))):
            rows.setdefault(r["LicenseNumber"], (r, label))
    ids = []
    with core.connect() as db:
        for number, (r, label) in rows.items():
            if len(ids) == BATCH:
                break
            if not core.phone_of(r["PhoneNumber"], "United States"):
                continue
            new = core.add_lead(
                db, tidy(r["BusinessName"]), place_id=f"cslb:{number}", niche="trades", country="United States",
                city=r["City"].title(), tz="America/Los_Angeles", phone=r["PhoneNumber"], source=f"California licence list, {county} County",
                evidence=f"[Licence]\n{label}. Licence {number}, first issued in {r['IssueDate'][-4:]}.")
            ids += [new] if new else []
        leads = [core.get(db, i) for i in ids]
    with ThreadPoolExecutor(10) as pool:
        found = list(pool.map(lambda x: website_of(x["company"], x["phone"]), leads))
    sited = 0
    for lead, url in zip(leads, found):
        if url:
            try:
                with core.connect() as db:
                    core.update(db, lead["id"], {"website": url})
                sited += 1
            except core.RuleError:
                pass  # two licences can share one website
    return {"place": f"{county} County", "added": len(ids), "with_website": sited, "done": len(ids) < BATCH}
