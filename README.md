# solvern.dev

The Solvern company page: one static HTML file, no build step, no JavaScript,
no external resources. Served by Cloudflare Pages from this repository —
every push to `main` deploys.

- `index.html` — the page (inline CSS, inline SVG favicon, a JSON-LD block naming Solvern and Weeksort, light and dark via `prefers-color-scheme`)
- `_headers` — Cloudflare Pages response headers (HSTS, a deny-everything CSP whose one script allowance is the JSON-LD block's hash, nosniff, referrer and permissions policies); edit the JSON-LD and that hash must be recomputed, the command is in the file
- `robots.txt`
- `wrangler.jsonc` — lets the Workers flow deploy this directory as static assets (`.assetsignore` keeps the repo files out); the Pages flow uses output directory `/`

To change the page: edit `index.html`, push. To preview locally: open the file in a browser.
