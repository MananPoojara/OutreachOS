# Roofing quote sample

- `../index.html` is the customer page, `../office.html` is what the office sees, with answers for the company owner below. Double click either to open it.
- `../RATING.md` is what our imagined customers and owner thought of it, and what the real company must give us.
- Yellow (`class="slot"`) marks what the real company fills in. Before a real site goes live, no yellow may be left, and the company must confirm every other line too: hours, visits, photos of what was found, and what the price includes.
- `roof.js` here is the 3D roof beside the form, `page.js` moves it. After changing one, run `./build.sh` (needs Node and internet the first time). It writes `../roof.js`; do not edit that file by hand.
- Uses Three.js and GSAP.
- The pictures in `../shots/` replace the 3D roof when a phone cannot show it or the person has turned motion off. Take them again if the roof changes: a page with `?shots` in its address exposes `window.__roof`.
- Fernway Roofing and every person shown are invented.

## Photos
Real photos of other people's work, used as placeholders. Replace them with the company's own. CC BY 2.0 asks us to name the photographer, so keep the line in the page footer while any of them is used.

| File | Photographer | Changed |
|---|---|---|
| `crew.jpg` | [joncallas](https://www.flickr.com/photos/19745294@N06/5303968859) | no |
| `repair.jpg` | [Bobolink](https://www.flickr.com/photos/24854893@N00/6944673534) | no |
| `new-roof.jpg` | [waitscm](https://www.flickr.com/photos/78341140@N00/8374856638) | cropped, brightened |
| `gutter.jpg` | [pointnshoot](https://www.flickr.com/photos/18244673@N00/362242286) | no |
| `example.jpg` | [DolfinDans](https://www.flickr.com/photos/60817368@N00/3724757059) | cropped |

3D roof textures: Poly Haven (polyhaven.com, CC0): `belfast_open_field`, `asphalt_02`, `red_brick_03`, `plywood`.
