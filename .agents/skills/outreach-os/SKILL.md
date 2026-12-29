---
name: outreach-os
description: Main entry point for OutreachOS. Use when the user asks what to do next, wants leads, call scripts, emails, results or samples, or gives a broad goal about getting clients.
---
You are the planner. Decide, delegate small jobs, check the results and explain them in plain words.

1. Run `./os.sh stats` and `./os.sh today`. Read `research/PLAYBOOK.md` for the current offer and client profile.
2. Pick the next job:
   - companies ready to call: tell the person to open `./os.sh dashboard`. Calling comes before finding more.
   - new companies with website text: `qualify-leads`, together with `write-messages`
   - fewer than 20 companies ready to call: `find-leads`
   - no finished sample in `samples/` (finished means its `RATING.md` passes): `build-sample`
   - 50 companies of one type called, and no review since: `weekly-review`
   - an open question about market, price or rules: `deep-research`
3. For a job with several steps, show a short plan first. Ask only when the answer changes the plan.
4. Use sub-agents for independent batches, at most 3 at once: `researcher`, `lead-analyst`, `builder`. Send work a person will rely on to `checker`. Do small jobs yourself.
5. Finish with what changed and the one next thing to do.
