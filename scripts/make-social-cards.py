"""Draw the share cards for every essay, and the site's default card.

    python3 scripts/make-social-cards.py            # all essays
    python3 scripts/make-social-cards.py <slug>     # one essay

Writes assets/social/<slug>-og.png (1200x630, link previews on LinkedIn, X,
Bluesky, WhatsApp) and assets/social/<slug>-sq.png (1080x1080, Instagram),
plus assets/og-card.png. Cards are laid out as HTML with the site's own fonts
and photographed with a headless browser, so long titles wrap and shrink to
fit instead of being cut off.

Needs:  pip install playwright && python3 -m playwright install chromium
Run it after adding an essay to assets/posts.json, then commit assets/social/.
"""
import base64, html, json, pathlib, sys
from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parents[1]
FONTS = ROOT / "assets" / "fonts" / "cards"
OUT = ROOT / "assets" / "social"

# One colour per essay series. Text sits on the colour, so every card in a
# series is recognisable in a feed before anyone reads it.
SERIES = {
    "Everyday":          ("#1c5a4f", "#cfe5dd", "Everyday behavioural economics"),
    "Health and policy": ("#203f60", "#cdd9e8", "Health decisions and policy"),
    "Methods":           ("#4b2c46", "#e6d2e2", "How preference research works"),
}

def font(name):
    return "data:font/woff2;base64," + base64.b64encode((FONTS / name).read_bytes()).decode()

CSS = """
@font-face{font-family:CardSerif;font-weight:600;src:url(%s)}
@font-face{font-family:CardSerif;font-style:italic;font-weight:400;src:url(%s)}
@font-face{font-family:CardSans;font-weight:400;src:url(%s)}
@font-face{font-family:CardSans;font-weight:500;src:url(%s)}
*{margin:0;padding:0;box-sizing:border-box}
body{background:#fff}
.card{position:relative;display:flex;flex-direction:column;background:var(--bg);color:#fbf9f4;overflow:hidden;font-family:CardSans}
.og{width:1200px;height:630px;padding:62px 76px 56px}
.sq{width:1080px;height:1080px;padding:84px 88px 80px}
.top{display:flex;justify-content:space-between;align-items:baseline;padding-bottom:22px;border-bottom:1.5px solid color-mix(in srgb,var(--tint) 45%%,transparent)}
.brand{font-family:CardSerif;font-weight:600;letter-spacing:-.01em}
.no{font-weight:500;color:var(--tint);letter-spacing:.02em}
.og .brand{font-size:30px}.og .no{font-size:21px}
.sq .brand{font-size:38px}.sq .no{font-size:26px}
.body{flex:1;display:flex;flex-direction:column;justify-content:center;min-height:0}
.title{font-family:CardSerif;font-weight:600;line-height:1.06;letter-spacing:-.018em;text-wrap:balance}
.desc{font-family:CardSerif;font-style:italic;font-weight:400;color:var(--tint);line-height:1.38;text-wrap:pretty}
.title,.desc{overflow:hidden;flex:none;position:relative}
.og .title{max-height:270px}.og .desc{margin-top:22px;max-height:112px;max-width:960px}
.sq .title{max-height:470px}.sq .desc{margin-top:34px;max-height:230px}
.foot{display:flex;justify-content:space-between;align-items:baseline;font-weight:500;color:var(--tint)}
.og .foot{font-size:21px}.sq .foot{font-size:26px}
.foot b{color:#fbf9f4;font-weight:500}
.mark{position:absolute;right:-40px;bottom:-120px;font-family:CardSerif;font-weight:600;color:var(--tint);opacity:.06;line-height:1;pointer-events:none}
.og .mark{font-size:420px}.sq .mark{font-size:620px;right:-60px;bottom:-190px}
""" % (font("source-serif-4-latin-600-normal.woff2"), font("source-serif-4-latin-400-italic.woff2"),
       font("ibm-plex-sans-latin-400-normal.woff2"), font("ibm-plex-sans-latin-500-normal.woff2"))

# Shrink a block until it fits its box, from a start size down to a floor.
FIT = """
function fit(sel, start, floor){document.querySelectorAll(sel).forEach(function(el){
 var s=start; el.style.fontSize=s+'px';
 var mx=parseFloat(getComputedStyle(el).maxHeight);
 while((el.scrollHeight>mx)&&s>floor){s-=1;el.style.fontSize=s+'px';}
 el.style.overflow='hidden';});}
fit('.og .title',86,48);fit('.og .desc',28,20);fit('.sq .title',112,62);fit('.sq .desc',38,27);
"""

def card(kind, bg, tint, top_right, title, desc, foot_left, foot_right, mark):
    return ('<div class="card %s" style="--bg:%s;--tint:%s"><div class="mark">%s</div>'
            '<div class="top"><span class="brand">Dr Genie</span><span class="no">%s</span></div>'
            '<div class="body"><h1 class="title">%s</h1><p class="desc">%s</p></div>'
            '<div class="foot"><span>%s</span><b>%s</b></div></div>'
            % (kind, bg, tint, html.escape(mark), html.escape(top_right), html.escape(title),
               html.escape(desc), html.escape(foot_left), html.escape(foot_right)))

def shoot(page, inner, path, w, h):
    page.set_content("<!DOCTYPE html><html><head><meta charset='utf-8'><style>%s</style></head><body>%s</body></html>" % (CSS, inner))
    page.evaluate("document.fonts.ready")
    page.add_script_tag(content=FIT)
    page.wait_for_timeout(60)
    page.locator(".card").screenshot(path=str(path))

def main(only=None):
    posts = json.load(open(ROOT / "assets/posts.json", encoding="utf-8"))
    order = {p["slug"]: i + 1 for i, p in enumerate(sorted(posts, key=lambda p: p["date"]))}
    OUT.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        page = b.new_page(viewport={"width": 1200, "height": 1100})
        for p in posts:
            if only and p["slug"] != only:
                continue
            bg, tint, series = SERIES.get(p["topic"], SERIES["Everyday"])
            n = order[p["slug"]]
            shoot(page, card("og", bg, tint, "Essay %d" % n, p["title"], p["description"],
                             series, "mesfingenie.com", str(n)), OUT / ("%s-og.png" % p["slug"]), 1200, 630)
            shoot(page, card("sq", bg, tint, "Essay %d" % n, p["title"], p["description"],
                             series, "@DrGenie", str(n)), OUT / ("%s-sq.png" % p["slug"]), 1080, 1080)
            print("card", p["slug"])
        if not only:
            bg, tint, _ = SERIES["Everyday"]
            shoot(page, card("og", bg, tint, "mesfingenie.com", "Mesfin Genie",
                             "Health economist at the University of Newcastle. Choice experiments, eye tracking and decision tools for health policy.",
                             "Senior Lecturer in Health Economics", "Newcastle, Australia", ""),
                  ROOT / "assets" / "og-card.png", 1200, 630)
        b.close()

if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else None)
