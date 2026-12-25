---
name: find-leads
description: Find new companies that match the client profile and save them. Use when the user asks for leads, companies or prospects in a place.
---
1. Read the client profile in `research/PLAYBOOK.md`. Choose a type and one place. In the US, only California for now (`research/02-rules-payments.md`).
   - Roofing and AC: `./os.sh trades "Sacramento"` takes 20 companies per run from the official licence list, all with phone numbers. Most come without a website; a person looks it up in Check. Skip steps 2 to 4.
   - Agencies: go on with step 2.
2. Run `./os.sh find "Toronto, Canada"`. It searches OpenStreetMap, removes duplicates, saves, reads websites and looks for an office phone number. The optional last number is the distance in km (1-50, normally 20).
3. Small result? Try other cities first. Business directories, association member lists and Reddit posts are good sources too: collect a few by hand in a CSV with `company,website,phone,country,city,timezone,contact_name,source,type` (time zone like `America/Toronto`, type `trades` or `agency`), then run `./os.sh import FILE.csv` and `./os.sh sites`.
4. Google Maps has more companies, but bulk copying breaks its terms. Say so and get a yes first. Then use `./os.sh find-maps "design agencies in Perth, Australia"`, or the `google-maps-scraper` MCP tools for a small preview followed by `./os.sh import`.
5. Report how many were added, skipped and could not be read. Then use `qualify-leads`.

Do not browse company websites one by one; the script does it. Never scrape LinkedIn. If OpenStreetMap is busy, wait a few minutes; do not loop.
