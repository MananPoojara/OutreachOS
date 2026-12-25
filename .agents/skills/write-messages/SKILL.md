---
name: write-messages
description: Write what the caller says and the email that goes with it. Use when the user asks for a call script, an opener, an email or a reply.
---
Read the offer and examples for the company's `type` in `research/PLAYBOOK.md`. For each company write:
- `opener`: 8-45 words, said aloud after the person agrees to listen. One true detail about their company, then what we do. Short sentences that are easy to say. The dashboard adds the greeting before it and the question after it, so leave both out.
- `email_subject`: 2-9 words, plain, true, about them.
- `email_body`: 25-110 words. One true detail, what we do, one question. The dashboard adds "Hi", and at the end the name, postal address and opt-out line. Leave all of those out. Do not mention a call; it may not have happened.

Write like one person talking to another. No links, no hype, no placeholders, no price, no claim that we already made something for them. Nothing free, no gift, no discount, no promise of more customers. Do not say what is wrong with their website, and do not use `[Site check]` or `[Licence]` notes as facts.

To improve the words of a company that is already on the call list, save only these fields:

```bash
./os.sh save <<'JSON'
[{"id": 1, "evidence_quote": "words copied exactly from the evidence", "opener": "...", "email_subject": "...", "email_body": "..."}]
JSON
```

The general script, the answers to "send me an email" or "why India", and the standard email are in `config.json` under `niches`. Change them only after the user agrees. A person makes every call and sends every email.
