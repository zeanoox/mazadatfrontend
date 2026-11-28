# Mazadat Web (مزادات)

Arabic RTL web client for the Mazadat real-time auction game: lobby, live auction rooms, collection, coin shop, leaderboard, profile, friends and admin panel (`#/admin`).

Plain HTML/CSS/JS with no build step. Everything lives in `public/`.

- Hosted as a Render static site (publish directory `public`), served at https://mazads.online through Cloudflare.
- Talks to the API at `https://api.mazads.online`. On `*.onrender.com` it uses `https://mazadat-api.onrender.com`, and locally it uses `http://localhost:8787`. Set `window.MAZADAT_API` to override this.

Run locally: `cd public && python3 -m http.server 8788`, then open http://localhost:8788.
