# Handoff
Last update: 2026-12-29, from the office (Claude Code, Opus 5.6).

## Goal
A call desk on one shared computer. Three roommates, one of them calls; a designer friend gets design work. The agent finds and prepares; people call and send by hand. Rules: `AGENTS.md`. Offer: `research/PLAYBOOK.md`.

## Works now
- Dashboard, autopilot, commands, skills, docs. 21 tests pass.
- Two types of company, each with its own script, email and results: roofing and AC (`outreach/licences.py`, California licence list) and agencies (`outreach/places.py`, OpenStreetMap).
- First sample, `samples/roofing-quote/`, rebuilt 2026-12-29 as a page a roofing company could use: call button, repairs, new roofs, licence and insurance, reviews, prices, and a quote form with a 3D roof that shows where the crew would look. Yellow marks what the real company fills in. `office.html` shows the request arriving and answers the owner's questions about us. Invented company. Not published. A real job still needs a small server to email the request. How to change it: `samples/roofing-quote/src/README.md`.
- `red-team` skill (from github.com/unicorn-marketers/red-team, MIT, with our rules on top): imagined customers and a company owner rate a sample, we rebuild, new reviewers rate again. `build-sample` now requires it. People: `research/personas.md`. Results: `RATING.md` beside each sample.
- The roofing sample has **not passed**: homeowners 22 and 38 (were 85 and 90), company owner 58 (was 72, needs under 40). Reasons and next steps: `samples/roofing-quote/RATING.md`.
- US: only California, because other states appear to need registration (`research/02-rules-payments.md`).

## Decided
- Test roofing and AC against agencies: 50 calls each, then keep the better one.
- Nothing is sent automatically. No LinkedIn automation. No spending.

## Not checked
- `red-team` run from Codex; so far only Claude Code has run it.
- A real Codex answer (`codex login` needed), a real call, a real email sent from Gmail.
- Google Maps scraping: breaks Google's terms, user has not decided.
- The sample on a real phone (only phone-sized windows on the office computer).
- Working from Antigravity: its docs say it reads `AGENTS.md` and `.agents/skills`; nobody has tried it here.

## Known limits
- A website was found for only some licensed companies; a person looks up the rest in Check.
- The licence list has no staff size. Public holidays are not known.
- Leads live in `data/` on one computer and are not in git. A new clone starts with an empty list. Make calls from one computer only.

## Next, in this order
1. Fill in who we are in `samples/roofing-quote/office.html` (caller's name, photo, city, phone, email, California hours). This repo is public, so the caller must agree first. Agree or remove the promises listed in `RATING.md`. Then rate once more as the company owner.
2. Log in to Codex, press Start, and read its first 10 decisions. Are they right? Fix `research/PLAYBOOK.md` if not.
3. Decide whether to publish the sample on a free host, so the caller can send a link after a call. Ask the designer friend to look at it first. Then update "Can I see your work?" in `config.json` and "Not true yet" in `research/PLAYBOOK.md`.
4. Make the first 10 calls. Change the script in `config.json` from what people really say.
5. Later: a page listing public posts from people asking for help, answered by hand.

## Set up at home
`git clone https://github.com/MananPoojara/OutreachOS.git`, then `./os.sh test` and `./os.sh dashboard`. This needs Python 3.11 or newer. `./os.sh setup` also needs Docker, used only for Google Maps.
