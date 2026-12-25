---
name: build-sample
description: Build a sample website, dashboard or automation that shows the team's quality, or adapt one after a prospect says yes.
---
1. Agree the brief in five lines: who it is for, the one problem, the one screen, what a visitor can do, what "finished" means. If the designer friend made a design, follow it exactly.
2. Build in `samples/<short-name>/`. Prefer plain HTML, CSS and JavaScript unless the brief needs more.
3. Use invented company names and data, and label it "Sample project". Never present it as past client work or copy a real company's private data.
4. For a prospect, start only after they say yes. Put their name, colours and logo in one `brand.json` per prospect under `samples/<short-name>/clients/<prospect>/`, so one never replaces another.
5. Check it at 390px and 1280px wide, with the keyboard, and with no errors in the browser.
6. Publishing makes it public. Ask before every deploy, then give the link and the steps used.
