import os
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

from unittest import mock

from outreach import auto, core, licences, places, sites

OPENER = "I saw you do branding and packaging. We build the website from your design and you keep the client."
WORDS = {"opener": OPENER, "email_subject": "Website builds for Studio", "email_body": OPENER + " " + OPENER}


def at(text):
    return datetime.fromisoformat(text).replace(tzinfo=timezone.utc)


class Rules(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        os.environ["OUTREACH_DB"] = str(Path(self.tmp.name) / "t.db")

    def tearDown(self):
        self.tmp.cleanup()

    def lead(self, db, n=1, stage="ready", country="Canada", tz="America/Toronto"):
        i = core.add_lead(db, f"Studio {n}", f"studio{n}.com", country=country, tz=tz, phone=f"(416) 555-01{n:02}",
                          evidence="We do branding and packaging.")
        db.execute("UPDATE leads SET stage = ? WHERE id = ?", (stage, i))
        return i

    def test_import_twice_and_shared_hosts(self):
        f = Path(self.tmp.name) / "a.csv"
        f.write_text("title,website,place_id,status\nA,https://www.a.com/x,p1,\nB,https://facebook.com/b,p2,\n"
                     "C,https://facebook.com/c,p3,\nD,d.com,p4,Permanently closed\n")
        with core.connect() as db:
            self.assertEqual(core.import_csv(db, f), {"added": 3, "skipped": 1})
            self.assertEqual(core.import_csv(db, f)["added"], 0)

    def test_phone_numbers(self):
        for text, country, want in (
                ("(416) 555-0199 ext 4", "Canada", "+14165550199"), ("+1-512-555-0100", "", "+15125550100"),
                ("03 9555 0100", "Australia", "+61395550100"), ("+61 (0)3 9555 0100", "Australia", "+61395550100"),
                ("0064 9 555 0100", "New Zealand", "+6495550100"), ("1300 555 010", "Australia", ""), ("+61 1300 555 010", "Australia", ""),
                ("0800 555 010", "New Zealand", ""),
                ("555-0100", "Canada", ""), ("2026-12-25", "Canada", ""), ("", "Canada", "")):
            self.assertEqual(core.phone_of(text, country), want, text)

    def test_office_hours(self):
        hours = lambda text: core.office_open("America/Toronto", at(text))
        self.assertEqual(hours("2026-12-28T15:00"), (True, ""))  # Monday 10:00
        self.assertEqual(hours("2026-12-28T12:00"), (False, "2026-12-28T14:00:00Z"))  # Monday 7:00
        self.assertEqual(hours("2026-12-25T23:00"), (False, "2026-12-28T14:00:00Z"))  # Friday evening
        self.assertEqual(core.office_open("", at("2026-12-28T15:00")), (None, ""))

    def test_no_answer_closes_after_the_limit_and_undo(self):
        with core.connect() as db:
            i = self.lead(db)
            for _ in range(core.CONFIG["max_no_answer"] - 1):
                core.act(db, i, "no_answer")
            self.assertEqual(core.view(db, core.get(db, i))["step"], "waiting")
            before = core.get(db, i)
            core.act(db, i, "no_answer")
            self.assertEqual(core.get(db, i)["stage"], "lost")
            self.assertEqual(core.undo(db, i), before)

    def test_callback_uses_their_clock(self):
        with core.connect() as db:
            i = self.lead(db)
            core.act(db, i, "callback", when="2099-01-05T10:00")
            self.assertEqual(core.get(db, i)["next_at"], "2099-01-05T15:00:00Z")
            for bad in ("", "2020-01-05T10:00"):
                with self.assertRaises(core.RuleError):
                    core.act(db, i, "callback", when=bad)

    def test_email_needs_permission_outside_the_us(self):
        with core.connect() as db:
            a, b = self.lead(db, 1), self.lead(db, 2, country="United States", tz="America/New_York")
            for i in (a, b):
                core.update(db, i, {"email": "sam@studio.com"})
            with self.assertRaises(core.RuleError):
                core.act(db, b, "emailed")  # no name and postal address yet
            core.set_setting(db, "me_name", "Asha")
            core.set_setting(db, "me_address", "1 Road, Pune")
            core.act(db, b, "emailed")
            with self.assertRaises(core.RuleError):
                core.act(db, a, "emailed")
            core.act(db, a, "asked_email", email="sam@studio.com")
            self.assertEqual(core.view(db, core.get(db, a))["email_block"], "")
            core.update(db, a, {"email": "other@studio.com"})  # permission was for the first address
            self.assertTrue(core.view(db, core.get(db, a))["email_block"])
            core.act(db, b, "do_not_contact")
            for kind in ("emailed", "callback", "keep"):
                with self.assertRaises(core.RuleError):
                    core.act(db, b, kind)

    def test_call_order(self):
        with core.connect() as db:
            night = self.lead(db, 1, tz="Australia/Sydney")
            day, email, bare = self.lead(db, 2), self.lead(db, 3), self.lead(db, 4)
            db.execute("UPDATE leads SET phone = '' WHERE id = ?", (bare,))
            core.act(db, email, "asked_email", email="a@b.com")
            db.execute("UPDATE leads SET next_at = '2026-12-28T14:30:00Z' WHERE id = ?", (email,))
            order = [x["id"] for x in core.board(db, at("2026-12-28T15:00"))]
            self.assertEqual(order, [email, day, night, bare])

    def test_agent_cannot_invent_facts(self):
        with core.connect() as db:
            i = self.lead(db, stage="new")
            base = {"id": i, "decision": "qualified", "fit_reason": "Design only", **WORDS,
                    "evidence_quote": "branding  and packaging"}
            for bad in ({"evidence_quote": "We need developers now"}, {"contact_name": "Bob"},
                        {"opener": OPENER + " See demo.pages.dev"}, {"opener": OPENER + " Synergy!"}, {"opener": "Hi"}):
                with self.assertRaises(core.RuleError):
                    core.agent_save(db, {**base, **bad})
            core.agent_save(db, base)
            self.assertEqual(core.get(db, i)["stage"], "ready")

    def test_default_words_pass_the_same_rules(self):
        c = core.CONFIG
        for n in c["niches"].values():
            said = " ".join([*n["call_script"].values(), *(a for _, a in n["answers"])])
            for text, words in ((n["call_script"]["opener"], c["words"]["opener"]), (n["email"]["body"], c["words"]["email_body"]),
                                (said, [1, 999])):  # words like "free" can bring US registration rules with them
                filled = text.replace("{company}", "Studio").replace("{me}", "Asha")
                self.assertEqual(core.text_problems(filled, words), [])

    def test_old_database_gets_the_type_column(self):
        with core.connect() as db:
            i = self.lead(db)
            db.execute("ALTER TABLE leads DROP COLUMN niche")
            db.execute("ALTER TABLE places DROP COLUMN niche")
        with core.connect() as db:
            self.assertEqual(core.get(db, i)["niche"], "agency")
            auto.seed_places(db)

    def test_licence_rows(self):
        row = {"BusinessType": "Corporation", "BusinessName": "GERDES HEATING & AIR LLC", "Status": "CLEAR", "IssueDate": "04/22/2004"}
        self.assertTrue(licences.keep(row, 2026))
        for bad in ({"BusinessType": "Sole Owner"}, {"IssueDate": "04/22/2025"}, {"BusinessName": "ACME BUILDERS"}, {"Status": "SUSPENDED"}):
            self.assertFalse(licences.keep({**row, **bad}, 2026), bad)
        self.assertEqual(licences.tidy("GERDES HVAC & AC HEATING, INC."), "Gerdes HVAC & AC Heating")
        self.assertIn("https://gerdesheatair.com", licences.guesses("Gerdes Heat & Air"))
        phones = lambda url, *_: ("ok", "x", ["(916) 555-0100"] if url.endswith("inc.com") else ["(916) 555-0199"])
        with mock.patch.object(sites, "read_site", side_effect=phones):
            self.assertEqual(licences.website_of("Gerdes Air", "+19165550100"), "https://gerdesairinc.com")
            self.assertEqual(licences.website_of("Gerdes Air", "+19165550111"), "")

    def test_added_website_is_read_again(self):
        with core.connect() as db:
            i = core.add_lead(db, "Gerdes Air", place_id="cslb:1", niche="trades", country="United States",
                              phone="(916) 555-0100", evidence="[Licence]\nRoofing.")
            core.update(db, i, {"website": "gerdes.com", "phone": "(916) 555-0100"})
            db.execute("UPDATE leads SET site_status = 'ok', evidence = evidence || ? WHERE id = ?",
                       ("\n\n[Site check]\nNo form.\n\n[Home https://gerdes.com]\nHello", i))
            shown = core.view(db, core.get(db, i))
            self.assertEqual((shown["checks"], shown["about"]), (["No form."], "Hello"))
            self.assertIn("quote", shown["say"][1])
            core.update(db, i, {"website": "https://gerdes.com"})  # unchanged, so nothing is read again
            self.assertEqual(core.get(db, i)["site_status"], "ok")
            core.update(db, i, {"website": "gerdes-air.com"})
            lead = core.get(db, i)
            self.assertEqual((lead["site_status"], lead["evidence"], lead["domain"]), ("", "[Licence]\nRoofing.", "gerdes-air.com"))
            other = self.lead(db)
            with self.assertRaises(core.RuleError):
                core.update(db, other, {"website": "www.gerdes-air.com"})

    def test_types_are_compared_after_enough_calls(self):
        with core.connect() as db:
            self.assertIn("Too early", core.stats(db)["advice"])
            with mock.patch.dict(core.CONFIG, review_calls_per_type=4):
                for n in range(1, 9):
                    i = self.lead(db, n)
                    db.execute("UPDATE leads SET niche = ? WHERE id = ?", ("trades" if n > 4 else "agency", i))
                    core.act(db, i, "interested" if n > 5 else "no_answer")
                self.assertIn("Roofing and AC does better: 3 of 4", core.stats(db)["advice"])

    def test_places_to_search_next(self):
        with core.connect() as db:
            auto.seed_places(db)
            first = auto.next_place(db)[1]
            for n in range(1, 4):
                db.execute("UPDATE leads SET niche = ? WHERE id = ?", (first, self.lead(db, n)))
            self.assertNotEqual(auto.next_place(db)[1], first)
            with self.assertRaises(core.RuleError):
                auto.add_place(db, "Dallas", "trades")

    def test_unchecked_us_states_are_skipped(self):
        spot = [{"lat": "1", "lon": "1", "display_name": "x", "address": {"country": "United States", "ISO3166-2-lvl4": "US-TX"}}]
        with mock.patch.object(places, "get_json", return_value=spot), self.assertRaises(places.UnknownPlace):
            places.find("Austin, United States")

    def test_website_problems(self):
        good, bad = sites.Page(), sites.Page()
        good.feed('<meta name="viewport" content="x"><form></form>')
        bad.feed("<p>hi</p>")
        self.assertEqual(sites.problems("https://a.com", [good]), ["The quick check found no problem."])
        self.assertEqual(len(sites.problems("http://a.com", [bad])), 3)

    def test_openstreetmap_rows(self):
        rows = list(places.parse([
            {"type": "node", "id": 1, "tags": {"name": "A", "contact:website": "a.com", "phone": "1", "office": "design"}},
            {"type": "way", "id": 2, "tags": {"office": "design"}}], "Canada", "Toronto", "America/Toronto"))
        for zone in places.ZONES:
            self.assertIsNotNone(core.zone_of(zone), zone)
        self.assertEqual([(r["company"], r["website"], r["place_id"], r["phone"], r["city"]) for r in rows],
                         [("A", "a.com", "osm:node/1", "1", "Toronto")])

    def test_autopilot(self):
        playbook = Path(self.tmp.name) / "p.md"
        ready = mock.patch.object(auto, "codex_ready", return_value=True)
        login = ready.start()
        self.addCleanup(ready.stop)
        with core.connect() as db:
            i = self.lead(db, stage="new")
            db.execute("UPDATE leads SET site_status = 'ok'")
            with mock.patch.object(auto, "PLAYBOOK", playbook):
                self.assertIsNone(auto.next_job(db)[0])  # the file does not exist yet
        bad = [{"id": i, "decision": "qualified", "fit_reason": "x", "evidence_quote": "invented words here", **WORDS}]
        with mock.patch.object(auto, "PLAYBOOK", playbook), mock.patch.object(auto, "ask_codex", return_value=bad) as ask:
            playbook.write_text("x")
            self.assertFalse(auto.step())  # off by default
            with core.connect() as db:
                auto.set_on(db, True)
            login.return_value = False
            self.assertFalse(auto.step())  # not logged in: say so, do not fail again and again
            login.return_value = True
            self.assertTrue(auto.step())
            self.assertTrue(auto.step())
            self.assertFalse(auto.step())  # two bad answers, then a person decides
            self.assertEqual(ask.call_count, 2)
            with core.connect() as db:
                self.assertEqual(core.get(db, i)["stage"], "new")
                self.assertEqual(auto.state(db)["stuck"], 1)
                db.execute("UPDATE leads SET agent_tries = 0")
                db.execute("DELETE FROM activity")
            ask.side_effect = core.RuleError("no internet")
            self.assertTrue(auto.step())
            self.assertFalse(auto.step())  # waits before trying a failed job again
            with core.connect() as db:
                db.execute("DELETE FROM activity")
                db.executemany("INSERT INTO activity (kind, text, status, at) VALUES ('qualify','','ok',?)",
                               [(core.now(),)] * auto.CFG["thinking_per_day"])
                self.assertIsNone(auto.next_job(db)[0])

    def test_host_header(self):
        for url, host in (("https://a.com/", "a.com"), ("https://a.com:443/", "a.com"), ("http://a.com:81/", "a.com:81")):
            self.assertEqual(sites.host_header(sites.urlsplit(url)), host)

    def test_private_addresses_blocked(self):
        for host in ("127.0.0.1", "192.168.1.1", "169.254.169.254", "localhost"):
            with self.assertRaises(OSError):
                sites.public_address(host, 80)


    def test_our_own_notes_are_not_a_quote(self):
        lead = {"evidence": "[Site check]\nWe did not see a form.\n\n[Home https://x.com]\nTile roof repairs in Folsom"}
        core.require_quote(lead, "Tile roof repairs")
        with self.assertRaises(core.RuleError):
            core.require_quote(lead, "We did not see a form")

if __name__ == "__main__":
    unittest.main()
