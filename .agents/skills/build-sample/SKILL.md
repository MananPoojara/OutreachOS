---
name: build-sample
description: Build a sample website, dashboard or automation that shows the team's quality, or adapt one after a prospect says yes.
---
1. Agree the brief in five lines: who it is for, the one problem, the one screen, what a visitor can do, what "finished" means. If the designer friend made a design, follow it exactly.
2. Build in `samples/<short-name>/`. Prefer plain HTML, CSS and JavaScript unless the brief needs more.
3. Use invented company names and data, and label it "Sample project". Never present it as past client work or copy a real company's private data.
4. For a prospect, start only after they say yes. Put their name, colours and logo in one `brand.json` per prospect under `samples/<short-name>/clients/<prospect>/`, so one never replaces another.
5. Check it at 390px and 1280px wide, with the keyboard, and with no errors in the browser.
6. Rate it with the `red-team` skill: the people in `research/personas.md` judge it, you rebuild what fails, then new reviewers judge again. A page for customers says first what the company does, where, and how to reach it. Leave marked spaces for the licence, reviews, photos and prices the real company must give; never fill them with invented ones. It is not finished without a `RATING.md` that passes, or a plain note from the user accepting what is left.
7. Publishing makes it public. Ask before every deploy, then give the link and the steps used.
