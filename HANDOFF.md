# Handoff
Last update: 2026-12-25, from the office (Claude Code, Opus 5.6).

## Goal
A call desk on one shared computer. Three roommates, one of them calls; a designer friend gets design work. The agent finds and prepares; people call and send by hand. Rules: `AGENTS.md`. Offer: `research/PLAYBOOK.md`.

## Works now
- Dashboard, autopilot, commands, skills, docs. 21 tests pass.
- Two types of company, each with its own script, email and results: roofing and AC (`outreach/licences.py`, California licence list) and agencies (`outreach/places.py`, OpenStreetMap).
- US: only California, because other states appear to need registration (`research/02-rules-payments.md`).

## Decided
- Test roofing and AC against agencies: 50 calls each, then keep the better one.
- Nothing is sent automatically. No LinkedIn automation. No spending.

## Not checked
- A real Codex answer (`codex login` needed), a real call, a real email sent from Gmail.
- Google Maps scraping: breaks Google's terms, user has not decided.
- Working from Antigravity: its docs say it reads `AGENTS.md` and `.agents/skills`; nobody has tried it here.

## Known limits
- A website was found for only some licensed companies; a person looks up the rest in Check.
- The licence list has no staff size. Public holidays are not known.
- Leads live in `data/` on one computer and are not in git. A new clone starts with an empty list. Make calls from one computer only.

## Next, in this order
1. Log in to Codex, press Start, and read its first 10 decisions. Are they right? Fix `research/PLAYBOOK.md` if not.
2. Build one website sample for an invented roofing company in `samples/` (skill `build-sample`), so the caller has something to show.
3. Make the first 10 calls. Change the script in `config.json` from what people really say.
4. Later: a page listing public posts from people asking for help, answered by hand.

## Set up at home
`git clone https://github.com/MananPoojara/OutreachOS.git`, then `./os.sh test` and `./os.sh dashboard`. This needs Python 3.11 or newer. `./os.sh setup` also needs Docker, used only for Google Maps.
