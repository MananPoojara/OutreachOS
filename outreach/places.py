"""Find companies in OpenStreetMap, whose licence (ODbL) allows reuse with credit."""
import json
import time
import urllib.error
import urllib.parse
import urllib.request

from . import core

AGENT = {"User-Agent": "outreach-lead-finder/1.0"}


# shortcut: a state with two time zones gets the one most of its people use; ask per city if calls land wrong.
ZONES = {
    "America/New_York": "US-CT US-DE US-DC US-FL US-GA US-IN US-KY US-ME US-MD US-MA US-MI US-NH US-NJ US-NY US-NC"
                        " US-OH US-PA US-RI US-SC US-VT US-VA US-WV",
    "America/Chicago": "US-AL US-AR US-IL US-IA US-KS US-LA US-MN US-MS US-MO US-NE US-ND US-OK US-SD US-TN US-TX US-WI",
    "America/Denver": "US-CO US-ID US-MT US-NM US-UT US-WY", "America/Phoenix": "US-AZ",
    "America/Los_Angeles": "US-CA US-NV US-OR US-WA", "America/Anchorage": "US-AK", "Pacific/Honolulu": "US-HI",
    "America/Toronto": "CA-ON CA-QC", "America/Vancouver": "CA-BC", "America/Edmonton": "CA-AB CA-NT",
    "America/Regina": "CA-SK", "America/Winnipeg": "CA-MB", "America/Halifax": "CA-NS CA-NB CA-PE",
    "America/St_Johns": "CA-NL", "Australia/Sydney": "AU-NSW AU-ACT", "Australia/Melbourne": "AU-VIC",
    "Australia/Brisbane": "AU-QLD", "Australia/Adelaide": "AU-SA", "Australia/Perth": "AU-WA",
    "Australia/Hobart": "AU-TAS", "Australia/Darwin": "AU-NT",
}
ZONE_OF = {state: zone for zone, states in ZONES.items() for state in states.split()}


class UnknownPlace(core.RuleError):
    pass


def get_json(url, data=None):
    for wait in (5, 15, None):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, data, AGENT), timeout=90) as r:
                return json.load(r)
        except urllib.error.HTTPError as err:
            if err.code not in (429, 502, 503, 504) or wait is None:
                raise core.RuleError(f"OpenStreetMap is busy or refused ({err.code}). Try again later.") from err
        except OSError as err:
            if wait is None:
                raise core.RuleError("Could not reach OpenStreetMap. Check the internet and try again.") from err
        time.sleep(wait)


def parse(elements, country, city="", tz=""):
    for e in elements:
        tags = e.get("tags", {})
        if tags.get("name"):
            yield {"company": tags["name"], "website": tags.get("website") or tags.get("contact:website") or "",
                   "place_id": f"osm:{e['type']}/{e['id']}", "country": country,
                   "city": tags.get("addr:city") or city, "tz": tz,
                   "phone": tags.get("phone") or tags.get("contact:phone") or "",
                   "source": "OpenStreetMap", "evidence": f"Category: {tags.get('office', '')}"}


def find(place, radius_km=20):
    query = urllib.parse.urlencode({"q": place, "format": "json", "limit": 1, "addressdetails": 1,
                                    "accept-language": "en"})
    spots = get_json("https://nominatim.openstreetmap.org/search?" + query)
    if not spots:
        raise UnknownPlace(f"Could not find the place '{place}'. Try 'City, Country'.")
    spot = spots[0]
    address = spot.get("address", {})
    state = address.get("ISO3166-2-lvl4", "")
    if state.startswith("US-") and state not in core.CONFIG["us_states"]:
        raise UnknownPlace(f"{place} was skipped. Some US states ask callers to register first, and only California is"
                           " checked. See research/02-rules-payments.md.")
    kinds = "|".join(core.CONFIG["office_types"])
    ql = (f'[out:json][timeout:60];nwr(around:{int(radius_km * 1000)},{float(spot["lat"])},{float(spot["lon"])})'
          f'["office"~"^({kinds})$"];out tags center;')
    found = get_json("https://overpass-api.de/api/interpreter", urllib.parse.urlencode({"data": ql}).encode())
    # Without a website there is no evidence to judge, so those are left out.
    rows = [r for r in parse(found["elements"], address.get("country", ""), place.split(",")[0].strip(),
                             ZONE_OF.get(state, "")) if r["website"]]
    with core.connect() as db:
        added = sum(bool(core.add_lead(db, r.pop("company"), r.pop("website"), r.pop("place_id"), **r)) for r in rows)
    return {"place": spot["display_name"], "found": len(found["elements"]), "with_website": len(rows), "added": added}
