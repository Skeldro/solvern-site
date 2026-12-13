#!/usr/bin/env python3
"""Writes the Dashcam pages, the sitemap and the CSP hashes. No dependencies.

    python3 src/build.py

Inputs, all under src/dashcam/:
  page.tmpl          the one page template
  strings/<lang>.json  the page's text in each language (plain text, no HTML;
                     same keys as en.json)
  site.json          whether the app is live on Google Play, and the dates

Outputs, committed like everything else (Cloudflare serves the repository as it
is; nothing is built on deploy):
  dashcam/index.html             English
  dashcam/<lang>/index.html      every other language that has a strings file
  sitemap.xml
  _headers                       only its script-src hash list is rewritten

A language appears on the site once its strings file exists; the pages then
link to each other (hreflang tags and the list in the footer).
"""
import base64
import hashlib
import html
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "src" / "dashcam"
ORIGIN = "https://solvern.dev"
APP_NAME = "Dashcam — Private Recorder"

# The languages Weeksort ships in, in the order weeksort.com lists them:
# (code used in the URL and in lang/hreflang, the language's own name, direction).
LANGUAGES = [
    ("en", "English", "ltr"),
    ("es", "Español", "ltr"),
    ("fr", "Français", "ltr"),
    ("pt", "Português", "ltr"),
    ("pl", "Polski", "ltr"),
    ("ru", "Русский", "ltr"),
    ("uk", "Українська", "ltr"),
    ("zh-Hans", "简体中文", "ltr"),
    ("ja", "日本語", "ltr"),
    ("ko", "한국어", "ltr"),
    ("ar", "العربية", "rtl"),
    ("he", "עברית", "rtl"),
]

JSONLD_RE = re.compile(r'<script type="application/ld\+json">(.*?)</script>', re.S)


def path_for(code):
    return "/dashcam/" if code == "en" else f"/dashcam/{code}/"


def esc(text):
    return html.escape(text, quote=True)


def keep_units(text):
    """200 MB, 16 GB: a no-break space, so a line never ends between the two."""
    return re.sub(r"(\d) (?=(?:MB|GB)(?![A-Za-z]))", "\\1\u00a0", text)


def csp_hash(block_text):
    digest = hashlib.sha256(block_text.encode("utf-8")).digest()
    return "sha256-" + base64.b64encode(digest).decode("ascii")


def load_strings():
    english = json.loads((SRC / "strings" / "en.json").read_text(encoding="utf-8"))
    out = {}
    for code, _, _ in LANGUAGES:
        file = SRC / "strings" / f"{code}.json"
        if not file.exists():
            continue
        strings = json.loads(file.read_text(encoding="utf-8"))
        missing = sorted(set(english) - set(strings))
        extra = sorted(set(strings) - set(english))
        empty = sorted(k for k, v in strings.items() if not isinstance(v, str) or not v.strip())
        if missing or extra or empty:
            sys.exit(f"{file.name}: missing {missing}, unknown {extra}, empty {empty}")
        out[code] = strings
    return out


def jsonld(code, strings, site):
    data = {
        "@context": "https://schema.org",
        "@type": "MobileApplication",
        "@id": f"{ORIGIN}/dashcam/#app",
        "name": APP_NAME,
        "url": ORIGIN + path_for(code),
        "description": strings["description"],
        "operatingSystem": "Android",
        "applicationCategory": "UtilitiesApplication",
        "isAccessibleForFree": True,
        "offers": {"@type": "Offer", "price": "0", "priceCurrency": "USD"},
        "image": f"{ORIGIN}/dashcam/icon.png",
        "screenshot": [f"{ORIGIN}/dashcam/menu.png", f"{ORIGIN}/dashcam/settings.png"],
        "publisher": {
            "@type": "Organization",
            "@id": f"{ORIGIN}#org",
            "name": "Solvern",
            "url": ORIGIN,
        },
    }
    if site["live"]:
        data["installUrl"] = site["play_url"]
    text = json.dumps(data, ensure_ascii=False, indent=2)
    # Nothing in a data block may look like markup to the HTML parser.
    return "\n" + text.replace("<", "\\u003c") + "\n"


def render(code, direction, all_strings, site, template):
    strings = all_strings[code]
    built = [lang for lang in LANGUAGES if lang[0] in all_strings]

    hreflang = [
        f'<link rel="alternate" hreflang="{c}" href="{ORIGIN}{path_for(c)}">' for c, _, _ in built
    ]
    hreflang.append(f'<link rel="alternate" hreflang="x-default" href="{ORIGIN}{path_for("en")}">')

    lang_links = []
    for c, name, d in built:
        if c == code:
            lang_links.append(f'      <li><span aria-current="page" lang="{c}" dir="{d}">{name}</span></li>')
        else:
            lang_links.append(
                f'      <li><a href="{path_for(c)}" lang="{c}" dir="{d}" hreflang="{c}">{name}</a></li>'
            )

    if site["live"]:
        status = f'  <p class="get"><a href="{esc(site["play_url"])}">{esc(strings["get_on_play"])}</a></p>'
    else:
        status = f'  <p class="status">{esc(strings["status_soon"])}</p>'

    english_page = code == "en"
    values = {
        "lang": code,
        "dir": direction,
        "url": ORIGIN + path_for(code),
        "hreflang_links": "\n".join(hreflang),
        "lang_links": "\n".join(lang_links),
        "status_block": status,
        "privacy_lang_note": "" if english_page else f' <span class="aside">{esc(strings["in_english"])}</span>',
        "note_app_english": "" if english_page else f'      <li>{esc(strings["note_app_english"])}</li>',
        "jsonld": jsonld(code, strings, site),
    }

    def fill(match):
        key = match.group(1)
        if key.startswith("t."):
            return esc(keep_units(strings[key[2:]]))
        return values[key]

    page = re.sub(r"\{\{([A-Za-z0-9_.]+)\}\}", fill, template)
    # A placeholder that filled with nothing leaves an empty line behind.
    return re.sub(r"\n[ \t]*\n(?=[ \t]*</ul>)", "\n", page)


def write_sitemap(all_strings, site):
    built = [c for c, _, _ in LANGUAGES if c in all_strings]
    alternates = "".join(
        f'    <xhtml:link rel="alternate" hreflang="{c}" href="{ORIGIN}{path_for(c)}"/>\n' for c in built
    ) + f'    <xhtml:link rel="alternate" hreflang="x-default" href="{ORIGIN}{path_for("en")}"/>\n'
    urls = [f"  <url>\n    <loc>{ORIGIN}/</loc>\n    <lastmod>{site['updated']}</lastmod>\n  </url>\n"]
    for c in built:
        urls.append(
            f"  <url>\n    <loc>{ORIGIN}{path_for(c)}</loc>\n    <lastmod>{site['updated']}</lastmod>\n{alternates}  </url>\n"
        )
    (ROOT / "sitemap.xml").write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" '
        'xmlns:xhtml="http://www.w3.org/1999/xhtml">\n' + "".join(urls) + "</urlset>\n",
        encoding="utf-8",
    )


def write_csp_hashes(pages):
    """Puts the hash of every page's JSON-LD block into _headers' script-src."""
    hashes = []
    for page in pages:
        for block in JSONLD_RE.findall(page.read_text(encoding="utf-8")):
            value = f"'{csp_hash(block)}'"
            if value not in hashes:
                hashes.append(value)
    headers = ROOT / "_headers"
    text = headers.read_text(encoding="utf-8")
    new_text, count = re.subn(
        r"(Content-Security-Policy:[^\n]*?script-src )[^;\n]*;",
        lambda m: m.group(1) + " ".join(hashes) + ";",
        text,
    )
    if count != 1:
        sys.exit("_headers: expected exactly one Content-Security-Policy line with script-src")
    longest = max(len(line) for line in new_text.splitlines())
    if longest > 2000:
        sys.exit(f"_headers: a line is {longest} characters; Cloudflare's limit is 2000")
    headers.write_text(new_text, encoding="utf-8")
    return len(hashes)


def main():
    site = json.loads((SRC / "site.json").read_text(encoding="utf-8"))
    template = (SRC / "page.tmpl").read_text(encoding="utf-8")
    all_strings = load_strings()

    pages = [ROOT / "index.html"]
    for code, _, direction in LANGUAGES:
        if code not in all_strings:
            continue
        out = ROOT / path_for(code).strip("/") / "index.html"
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(render(code, direction, all_strings, site, template), encoding="utf-8")
        pages.append(out)

    write_sitemap(all_strings, site)
    hashes = write_csp_hashes(pages)
    skipped = [c for c, _, _ in LANGUAGES if c not in all_strings]
    print(f"{len(pages) - 1} Dashcam pages, {hashes} CSP hashes, sitemap.xml written.")
    if skipped:
        print("No strings file yet for:", ", ".join(skipped))


if __name__ == "__main__":
    main()
