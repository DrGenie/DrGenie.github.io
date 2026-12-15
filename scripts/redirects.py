"""Post-render: keep old addresses working after the December 2026 merge.

Pages that were folded into Profile, Research and Teaching get a small page
at their old address that forwards to the new place. Links already shared
(on CVs, slides, social posts) keep working. The old papers address also
lists every paper title, so search engines and readers without JavaScript
still find them, and the deploy check in .github/workflows/publish.yml, which
counts papers at that address, keeps passing.
"""
import html, json, os, pathlib

ROOT = pathlib.Path(__file__).resolve().parents[1]
OUT = pathlib.Path(os.environ.get("QUARTO_PROJECT_OUTPUT_DIR", ROOT / "_site"))
if not OUT.is_absolute():
    OUT = ROOT / OUT

MOVES = {
    "about": "/",
    "cv": "/#cv",
    "publications": "/research/#papers",
    "tools": "/research/#tools",
    "grants": "/research/#grants",
    "conferences": "/research/#grants",
    "writing": "/teaching/#essays",
    "supervision": "/teaching/#supervision",
}

PAGE = """<!DOCTYPE html>
<html lang="en-AU">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Moved | Mesfin Genie</title>
<link rel="canonical" href="https://mesfingenie.com{to}">
<meta http-equiv="refresh" content="0; url={to}">
<meta name="robots" content="noindex, follow">
<script>location.replace("{to}");</script>
<style>body{{font:16px/1.6 system-ui,sans-serif;max-width:680px;margin:3rem auto;padding:0 20px;color:#1c2024}}a{{color:#1c5a4f}}li{{margin:.3rem 0}}</style>
</head>
<body>
<p>This page has moved to <a href="{to}">{label}</a>.</p>
{extra}
</body>
</html>
"""

pubs = json.load(open(ROOT / "assets/publications.json", encoding="utf-8"))
pubs = [p for p in pubs if p.get("type", "journal") == "journal"]
pubs.sort(key=lambda p: p.get("sort_date") or f"{p['year']}-01", reverse=True)
paper_list = "<ul>\n" + "\n".join(
    '<li><p class="rec-title"><a href="%s">%s</a> (%s)</p></li>'
    % (html.escape(p.get("doi_url") or p.get("url") or "/research/#papers"), p["title"], p["year"])
    for p in pubs) + "\n</ul>"

for old, to in MOVES.items():
    d = OUT / old
    d.mkdir(parents=True, exist_ok=True)
    label = "mesfingenie.com" + to
    extra = paper_list if old == "publications" else ""
    (d / "index.html").write_text(PAGE.format(to=to, label=label, extra=extra), encoding="utf-8")

print(f"[redirects] {len(MOVES)} old addresses forward to their new pages")
