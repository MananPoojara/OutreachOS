---
name: qualify-leads
description: Decide which new companies fit the client profile, using only text from their own website. Use after finding leads.
---
1. Run `./os.sh batch --limit 10`. It lists only companies with a phone number and website text. Stop if the list is empty.
2. Compare each company with the profile for its `type` in `research/PLAYBOOK.md`. For more than 10 companies, give separate batches to `lead-analyst`; get each batch with a higher limit (maximum 15) and split it by id so nobody repeats work.
3. For each good company also write the call and email words with the `write-messages` skill.
4. Save the answers:

```bash
./os.sh save <<'JSON'
[{"id": 1, "decision": "qualified", "fit_reason": "Branding studio; sells websites and does not mention developers",
  "evidence_quote": "words copied exactly from the evidence", "contact_name": "", "contact_role": "",
  "opener": "...", "email_subject": "...", "email_body": "..."}]
JSON
```

- `decision` is `qualified` or `rejected`. When the text is not enough to tell, reject and say why. A rejected company needs only `id`, `decision` and `fit_reason`.
- `fit_reason` is read by the caller a second before the call. One short, plain sentence.
- `contact_name` only if the evidence names the owner or a founder. Otherwise leave it empty.
- Not seeing developers on a website does not prove they have none. Write "does not mention".
- Text under `[Site check]` and `[Licence]` is our own note. Use it to decide, never as `evidence_quote`.
- Fix any item in `errors` from its evidence. Never bend a quote to pass the check.
5. Repeat until done. Report the numbers and the most common reason for rejection.
