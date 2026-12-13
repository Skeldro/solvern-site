# solvern.dev

The Solvern company site: static HTML, no JavaScript, no external resources.
Served by Cloudflare Pages from this repository — every push to `main` deploys,
and nothing is built on deploy: the files are served as they are committed.

- `index.html` — the company page (inline CSS, inline SVG favicon, a JSON-LD block naming Solvern, Weeksort, the Dashcam app and Weeksort Hours, light and dark via `prefers-color-scheme`). Written by hand.
- `dashcam/` — the page for the Android app "Dashcam — Private Recorder", in the twelve languages Weeksort ships in: `dashcam/index.html` is English, `dashcam/<lang>/index.html` the others, plus the page's four images. **The HTML here is generated — do not edit it by hand.**
- `src/` — what the Dashcam pages are generated from:
  - `src/dashcam/page.tmpl` — the one page template
  - `src/dashcam/strings/<lang>.json` — the page's text per language (plain text, same keys as `en.json`). The translations were made by machine from `en.json` and have not been checked by native speakers.
  - `src/dashcam/site.json` — `live` (is the app on Google Play yet), the Play URL, and the date the sitemap reports
  - `src/build.py` — writes the pages, `sitemap.xml` and the CSP hashes; plain Python 3, no dependencies
- `sitemap.xml` — generated; lists every page with its language alternates
- `404.html` — the not-found page. Its presence is what makes Cloudflare Pages answer unknown addresses with a 404 and not with the home page.
- `_headers` — Cloudflare Pages response headers (HSTS, a CSP that admits this site's own images and each page's JSON-LD block by its hash and refuses everything else, nosniff, referrer and permissions policies). The hash list is generated.
- `robots.txt`
- `wrangler.jsonc` — lets the Workers flow deploy this directory as static assets (`.assetsignore` keeps the repo files out); the Pages flow uses output directory `/`

## Changing things

Company page: edit `index.html`. If you changed anything inside its JSON-LD
block, run `python3 src/build.py` so the hash in `_headers` follows. Push.

Dashcam pages: edit the template, a strings file or `site.json`, then run

    python3 src/build.py

and commit the sources together with what it wrote. A change to the English
text needs the same change in the other eleven strings files; the script stops
if a file is missing a key.

When the app is live on Google Play: set `"live": true` and today's date in
`src/dashcam/site.json`, run the script (every page then shows a "Get it on
Google Play" link in place of the "coming" line), and update the Dashcam entry's
status line in `index.html` by hand.

Weeksort Hours (the free hours and pay tracker for Android) has an entry on the
company page only; its own pages live on weeksort.com, at `/tools/hours-tracker/`,
and are not served until Weeksort ships them. When they are up, make the entry's
name a link to `https://weeksort.com/tools/hours-tracker/` and give its JSON-LD
node that `url`; when the app is on Google Play, change its status line and add
the Play link (`https://play.google.com/store/apps/details?id=dev.solvern.weeksort.hours`).
Run `python3 src/build.py` after either, for the hash.

To preview locally: `python3 -m http.server` in this directory and open
`http://localhost:8000/dashcam/` (the pages use root-relative addresses, so
opening the files directly shows them without images).
