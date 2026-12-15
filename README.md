# Mazadat Web (مزادات)

Arabic RTL web client for the Mazadat real-time auction game: lobby, live
auction rooms, collection, coin shop, leaderboard, profile, friends and admin
panel (`#/admin`).

Plain HTML/CSS/JS with no build step. Everything lives in `public/`.

- Hosted as a Render static site (publish directory `public`), served at
  https://mazads.online through Cloudflare.
- Talks to the API at `https://api.mazads.online`. On `*.onrender.com` it uses
  `https://mazadat-api.onrender.com`, and locally `http://localhost:8787`.
  Set `window.MAZADAT_API` (or `localStorage.api`) to override.

Run locally: `cd public && python3 -m http.server 8788`.

## Art

There are no emoji in the game content. Items, characters, cities and lot
containers are **3D renders** served from `public/art/*.webp`; UI chrome
(lock, star, trophy, nav) is an inline SVG sprite sheet in `index.html`, so it
stays crisp at 16 px where a downscaled render would turn to mush.

- The API sends both `sprite` (a render name) and the legacy `icon` (emoji) for
  every item, user, city and lot. The client prefers `sprite` and **falls back
  to the emoji** if the image 404s, so a partial art deploy degrades to the old
  look instead of showing blank squares.
- Assets are ~17 KB each, about 1.3 MB for the full set. They are committed to
  the repo and served by Render. If/when Cloudflare R2 is enabled, point `ART`
  in `app.js` at the bucket's CDN subdomain — nothing else changes.
- To regenerate or add art, see `tools/render/README.md`.

## Deploying

Run `python3 -I tools/stamp.py` **before every deploy** that touches art, JS or
CSS, then commit the result.

The art is served under stable filenames (`/art/coin.webp`), so when a render
changes the URL does not — a browser that visited earlier keeps serving the old
image from cache and the site looks un-deployed even though it is live. The
stamp appends `?v=<build>` to `app.js`, `style.css`, every `/art/*.webp` and
every `/models/*.glb`, which makes each deploy a fresh URL. This bit us once:
the photoreal-to-cartoon re-render shipped under identical filenames.

## Map

Cities are **not** hand-placed percentages. `app.js` holds real coastline
rings and each city's true lon/lat, projected together, so a city lands in its
correct position by construction — adding one means typing its coordinates.

Because six of the eight cities cluster in the Gulf, the map frames only the
cities the player has opened (plus the next one) and widens as they progress,
instead of showing a mostly-empty ocean from the start.

## Local testing without the backend

`tools/mockapi.py` serves `public/` plus a fixture `/api/*`, which is enough to
exercise every view:

```bash
python3 -I tools/mockapi.py public 8801
# then open http://localhost:8801 and set localStorage.api = 'http://localhost:8801'
```
