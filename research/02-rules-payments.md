# Rules and payments (checked 2026-12-25)

All sources checked 2026-12-25. **Page** = page opened and read. **Snippet** = search summary only, not opened. Confidence: H / M / L. Not legal or tax advice.

## 1. LinkedIn (free account)

| Rule | Source | Conf. |
|---|---|---|
| Personalised notes: **3 per month**, 200 characters each (older snippets say 5; ignore) | [Personalize invitations](https://www.linkedin.com/help/linkedin/answer/a563153), page | H |
| Invitation limits apply to all members; excess or automation can restrict the account; most restrictions lift within a week | [Restrictions](https://www.linkedin.com/help/linkedin/answer/a551012), page | H |
| **No official weekly number found.** The often-quoted ~100/week is third-party lore | same | L for any number |
| After withdrawing, no re-invite to that person for **up to 3 weeks** | [Withdraw](https://www.linkedin.com/help/linkedin/answer/a568295), page | H |
| No bots, scripts, extensions or AI agents that scrape, copy profile/contact data, add contacts or send messages | [User Agreement, effective 3 Nov 2025](https://www.linkedin.com/legal/user-agreement); [Prohibited software](https://www.linkedin.com/help/linkedin/answer/a1341387), pages | H |

So the tool may track and remind, but must not log in to, read from, or click on LinkedIn. A human does every action, each from their own real account.

## 2. Google Maps

- Maps terms (modified 27 Jan 2026) prohibit copying content (with exceptions), **mass download/bulk feeds**, and using Maps to build a **business listings database, mailing list or telemarketing list** (that clause is worded around substitute or similar services; the copy and mass-download bans are not). [Terms](https://maps.google.com/help/terms_maps/), page, H.
- Maps Platform (API) terms ban scraping, including copying and saving business names and addresses. They bind API customers. [Terms](https://cloud.google.com/maps-platform/terms), page, H.
- Realistic risk (my judgement, M/L): scraping public listings breaches the terms. Likely consequences at small volume are CAPTCHAs, IP blocks or Google account action; a lawsuit is unlikely but not impossible. Low volume reduces the risk, not the breach. Do not scrape while signed in to an account you care about. Lawyer if the data will be resold or volume grows.

## 3. Cold email

| Country | Cold B2B email without consent? | Key rules |
|---|---|---|
| **US** | **Allowed** if compliant | No false headers or deceptive subject; identify as an ad; physical postal address; opt-out honoured within 10 business days; up to $53,088 per email; B2B not exempt. [FTC](https://www.ftc.gov/business-guidance/resources/can-spam-act-compliance-guide-business), page, H |
| **Canada** | **Unsafe by default** | Implied consent from a published address only if conspicuously published, no "no unsolicited mail" statement, and message relevant to their role. Sender must prove it; keep URL and screenshot. Identification and unsubscribe required. [CRTC FAQ](https://crtc.gc.ca/eng/com500/faq500.htm), [guidance](https://crtc.gc.ca/eng/com500/guide.htm), snippet (site blocked fetch), M |
| **Australia** | **Unsafe by default** | Consent required. Publication alone is not consent; narrow exception for conspicuously published work addresses, no opt-out statement, role-relevant ([Spam Act Sch 2 cl 4](https://www.austlii.edu.au/cgi-bin/viewdoc/au/legis/cth/consol_act/sa200366/sch2.html), snippet, M). **Address-harvesting software and lists made with it are banned**; unsubscribe within 5 working days ([ACMA](https://www.acma.gov.au/avoid-sending-spam), page, H) |
| **New Zealand** | **Unsafe by default** | Same three-part published-address exception as Canada; unsubscribe effective after 5 working days; **harvesting software and harvested lists banned** in connection with unsolicited commercial email. [UEMA 2007](https://www.legislation.govt.nz/act/public/2007/7/en/latest/), page, H |
| **UK** | **Companies/LLPs: allowed. Sole traders and most partnerships: unsafe, consent needed** | Identify yourself, give opt-out. Named work addresses are also personal data under UK GDPR: lawful basis (usually legitimate interests), privacy information, absolute right to object. [ICO B2B](https://ico.org.uk/for-organisations/direct-marketing-and-privacy-and-electronic-communications/business-to-business-marketing/), snippet (blocked), M |

- A scraper that collects emails from websites may count as harvesting software. Do not email scraped addresses in AU/NZ without a lawyer's view.
- Senders in India are not automatically outside these laws.
- The exceptions for Canada, Australia and NZ are usable only address by address, with recorded evidence.
- Indian data-protection duties (DPDP) were not researched.

## 4. Getting USD into India

| Service | Cost | FIRA / notes | Conf. |
|---|---|---|---|
| **Skydo** | $19 to $2,000; $29 for $2,001-10,000; 0.3% above; plus 18% GST; no FX markup | Free FIRA. [Pricing](https://www.skydo.com/pricing), page. Individual eligibility not checked | H for fees |
| **Wise** | Conversion fee (from about 1.13%) plus 18% GST | India receiving details are via Wise **Business** (freelancers eligible); FIRA about US$2 per transfer. Wire fee statements conflict. [Help](https://wise.com/help/articles/71lNXW0Ls3gEFhUH8PtodV/receiving-payments-for-indian-businesses), snippet | L-M |
| **Payoneer** | USD receipt reported free for India; withdrawal to INR listed as 1-4% | Free digital FIRA advertised; possible $29.95 annual fee under low receipts. [Pricing](https://www.payoneer.com/en-in/about/pricing/), snippet | L |
| **PayPal** | **4.40% + US$0.30**, plus conversion spread (page last updated Mar 2024) | India accounts: international payments only. FIRA process not checked. [Fees](https://www.paypal.com/in/business/paypal-business-fees), page | H for headline |

**GST** (snippet, [secondary source](https://ksmg.co/explainers/gst-registration/export-of-services), M):
- Registration threshold for services is ₹20 lakh aggregate turnover (₹10 lakh in Manipur, Mizoram, Nagaland, Tripura), exports included.
- Exports are zero-rated if all conditions of IGST s.2(6) are met. Once registered, file an LUT (RFD-11) each financial year to export without paying IGST.
- Importing paid foreign software may trigger compulsory registration (reverse charge).

**Purpose codes** ([RBI list](https://www.rbi.org.in/upload/notification/pdfs/52220.pdf), old circular, page, M): P0802 software consultancy/implementation; P1006 business and management consultancy; P1007 advertising and market research. Pick what matches the invoice.

**CA needed** for: who invoices and how the three split income (three individuals vs. partnership/LLP; turnover and tax differ), GST registration, purpose code, income tax.

## 5. Free tiers

- Cloudflare Pages Free: 500 builds/month, 20,000 files per site, 25 MiB per file, 100 custom domains per project. [Limits](https://developers.cloudflare.com/pages/platform/limits/), page, H.
- Loom Starter: 25 videos per person, 5 minutes each. [Pricing](https://www.loom.com/pricing), page, H.

## 6. Reddit

- Banned: "repeated or unsolicited mass engagement", manual or automated, including **mass unsolicited chats/private messages**, repetitive promotional posts, and spam-enabling bots or AI tools. [Spam policy](https://support.reddithelp.com/hc/en-us/articles/360043504051-Spam), page, H.
- If posts are mainly links to your own business, be careful about frequency or buy ads. Each subreddit adds its own rules, often stricter. No official "10% rule" seen. [Rules](https://redditinc.com/policies/reddit-rules), page, H.

## Rules the software must enforce

1. No automated LinkedIn access, scraping or sending.
2. (Dropped: LinkedIn invites are no longer part of the system.)
3. (Dropped with it.)
4. Email blocked for CA/AU/NZ unless consent or published-address evidence (URL, date, screenshot, no opt-out statement, relevance) is recorded; AU/NZ never to scraper-harvested addresses.
5. UK email only to confirmed companies/LLPs.
6. Every email: true sender identity, postal address, working opt-out.
7. Permanent suppression list, applied immediately, across all three senders.
8. Store minimum data with source and date; delete on request.

## Calling (added 2026-12-25)
Read as search summaries, not full pages, unless you open the link yourself. Check the official page before calling a new country.

| Country | What we found | Source |
|---|---|---|
| United States | Federal: most live sales calls to businesses are exempt from the Do Not Call list. Personal mobiles are a risk. **States have their own rules, see below. Call only California for now.** | [FTC guide](https://www.ftc.gov/business-guidance/resources/complying-telemarketing-sales-rule) |
| Canada | Calls to businesses are exempt from the national list, but the caller is still reported to need a free registration first and must keep its own do-not-call list. | [CRTC registration](https://crtc.gc.ca/eng/phone/telemarketing/reg.htm), [CRTC business rules](https://crtc.gc.ca/eng/phone/telemarketing/biz.htm) |
| Australia | Mobiles also used at home may be on the register. No calls on Sundays or public holidays. Show your number, say who you are and why you call, and end the call when asked. | [Industry standards](https://www.donotcall.gov.au/industry/industry-overview/industry-standards) |
| New Zealand | Calls to businesses appear legal. No official page confirmed this. | [Overview, not official](https://switchstack.io/cold-calling-laws-by-country) |

### US states
We read the law text of these states. This is our reading, not legal advice. Ask the state office before relying on it.

| State | What we read | Use it? |
|---|---|---|
| California | A caller appears to need registration only for certain offers: prizes, free extras, prices "below" normal, or hiding who they are. A plain, honest offer appears fine. [Law](https://california.public.law/codes/business_and_professions_code_section_17511.1) | Yes |
| Oregon | Similar narrow rule, appears fine. But a search around Portland also returns companies in Washington. [Law](https://oregon.public.law/statutes/ors_646.551) | Not now |
| Washington | Registration appears needed, also for calls from outside. The business exception covers only goods for resale or manufacturing. [Definition](https://app.leg.wa.gov/rcw/default.aspx?cite=19.158.020), [registration](https://app.leg.wa.gov/rcw/default.aspx?cite=19.158.050) | No |
| Texas | Registration appears needed. The business exception covers only resale or manufacturing. [Law](https://texas.public.law/statutes/tex._bus._and_com._code_section_302.056) | No |
| Colorado | Registration looks likely; we did not open the list of exceptions. [Law](https://colorado.public.law/statutes/crs_6-1-302) | No |
| Others | Not checked. | No |

`find` refuses other US states (`us_states` in `config.json`). It cannot check a company you add by hand, so check the state yourself.

What the software does: it shows offices as open Monday to Friday 9:00-17:00 in their time, warns outside those hours, and never brings back a "Do not contact" company. It does not know public holidays.

