# OutreachOS

A call desk for finding clients outside India. The agent finds companies and prepares each call. **You make the calls and send the emails.**

## Start (once)
1. `./os.sh setup`
2. `codex login`, so the agent can choose good companies and write the words. Without it, you choose companies yourself in Check and use the standard script.
3. `./os.sh dashboard`. Open http://127.0.0.1:8787, press **Your details** and fill in your name and postal address. Then press **Start** on the Find page.

## How it flows
| Step | Who | What happens |
|---|---|---|
| Find | Agent | Takes roofing and AC companies from California's licence list and agencies from OpenStreetMap, and reads their websites |
| Check | Agent or you | Keep or skip. Most roofing and AC companies come without a website: press Search Google, check that the phone number matches, then add the address |
| Call | You | Call the one on top, read the script, press what happened. The next one opens |
| Waiting | Nobody | Call backs and second tries return to Call on their date |
| Interested | You | Pass it to your designer friend on WhatsApp, or send a price |
| Design | Your friend | You send the finished design with a price |
| Deals | You | Won or lost |

**Email:** press Write email, check the words, press Open in Gmail, and press Send there. Then press "Yes, sent". The company returns to Call three working days later.
In Canada, Australia and New Zealand the email button opens only after the person asked for an email on a call.

Every Friday: `./os.sh agent "Do the weekly review"`.
Change the script, the answers and the email text in `config.json`. Codex runs at most 12 times a day; that limit, the models and the first places are there too, under `auto`. Each type of company has its own words under `niches`.
Ask Codex anything in plain words, for example `./os.sh agent "Research what small agencies in Canada pay for landing pages"`. Say yes when it asks if you trust this folder.

## The test
Call 50 roofing and AC companies and 50 agencies, then compare them under Results. Keep the type that gives more interested people.

## Good to know
- **United States: call only California for now.** Texas and Washington appear to need a registration first, and Colorado probably does. Do not offer anything free, a gift or a discount. See `research/02-rules-payments.md`.
- The dashboard works only on this computer, and the agent works only while it is open.
- Call buttons open the calling app on this computer, if it has one. Otherwise dial the number from your phone. International calls cost money, so check your phone plan first.
- Canada: the free registration with the national Do Not Call list operator comes before the first call. Rules per country: `research/02-rules-payments.md`.
- The screen does not know public holidays.
- **Google Maps:** `find-maps` and the Google Maps connection copy listings, which Google's terms forbid. A block is the likely risk. `find` uses OpenStreetMap, which allows it but has fewer companies. Company data © OpenStreetMap contributors (ODbL).
- Run `./os.sh backup` every week and keep a copy somewhere else.
- `data/` holds people's details. Do not share it. Delete a person's details if they ask.
- Before the first payment, ask a CA who should invoice and whether GST applies. Notes: `research/02-rules-payments.md`.
