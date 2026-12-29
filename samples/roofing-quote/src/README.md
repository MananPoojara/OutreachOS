# Roofing quote sample

- `../index.html` is the customer page, `../office.html` is what the office sees. Double click either to open it.
- `roof.js` here is the 3D roof, `page.js` the scrolling. After changing one, run `./build.sh` (needs Node and internet the first time). It writes `../roof.js`; do not edit that file by hand.
- Uses Three.js, GSAP with ScrollTrigger, and Lenis. Framer Motion needs React and Anime.js does the same job as GSAP, so neither is used.
- The pictures in `../shots/` replace the 3D roof when a phone cannot show it or the person has turned motion off. Take them again if the roof changes: a page with `?shots` in its address exposes `window.__roof`.
- Photos from Poly Haven (polyhaven.com, CC0): `belfast_open_field`, `asphalt_02`, `red_brick_03`, `plywood`.
- Fernway Roofing and every person shown are invented.
