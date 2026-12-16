"""Draw the social images for every essay.

    python3 scripts/make-social-cards.py              # every essay
    python3 scripts/make-social-cards.py <slug>       # one essay
    python3 scripts/make-social-cards.py --kit DIR    # also write a posting kit

For each essay in assets/posts.json, with its lines from assets/engage.json:

  assets/social/<slug>-og.png   1200x630   link previews (LinkedIn, Facebook,
                                           X, WhatsApp, Bluesky)
  assets/social/<slug>-sq.png   1080x1080  the square card the site's
                                           Instagram button shares

With --kit DIR it also writes, outside the website, a folder per essay with a
4:5 carousel (1080x1350 slides), captions for each platform, alt text, a
posting plan, and kit.html to browse everything and copy captions.

Cards are laid out as HTML in the site's own fonts and photographed with a
headless browser, so text wraps and shrinks to fit rather than being cut off.
Needs:  pip install playwright && python3 -m playwright install chromium
"""
import base64, csv, datetime, html, json, pathlib, re, shutil, sys
from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parents[1]
FONTS = ROOT / "assets" / "fonts" / "cards"
OUT = ROOT / "assets" / "social"
SITE = "https://mesfingenie.com"

# One colour per series, with a pale partner for panels.
SERIES = {
    "Everyday":          dict(c="#1c5a4f", soft="#e4efea", name="Everyday economics",
                              tags="#behaviouraleconomics #economics #psychology #decisionmaking"),
    "Health and policy": dict(c="#21456b", soft="#e4ebf3", name="Health decisions",
                              tags="#healtheconomics #behaviouraleconomics #healthpolicy #decisionmaking"),
    "Methods":           dict(c="#5a2e51", soft="#f0e5ee", name="How preference research works",
                              tags="#healtheconomics #research #choicemodelling #economics"),
}
PAPER, INK, MUTED = "#f7f7f4", "#15181b", "#5b636b"

def font(n):
    return "data:font/woff2;base64," + base64.b64encode((FONTS / n).read_bytes()).decode()

CSS = """
@font-face{font-family:CardSerif;font-weight:600;src:url(%s)}
@font-face{font-family:CardSerif;font-style:italic;font-weight:400;src:url(%s)}
@font-face{font-family:CardSans;font-weight:400;src:url(%s)}
@font-face{font-family:CardSans;font-weight:500;src:url(%s)}
*{margin:0;padding:0;box-sizing:border-box}
body{background:#fff}
.c{position:relative;overflow:hidden;font-family:CardSans;color:%s;background:%s;display:flex;flex-direction:column}
.serif{font-family:CardSerif;font-weight:600;letter-spacing:-.015em;line-height:1.08;text-wrap:balance}
.fit{overflow:hidden;flex:none;width:100%%;min-width:0}
.chip{display:inline-block;background:var(--c);color:#fff;font-weight:500;border-radius:999px;white-space:nowrap}
.muted{color:%s}
.row{display:flex;justify-content:space-between;align-items:center}
.brand{font-family:CardSerif;font-weight:600}
.band{background:var(--c);color:#fff}
.soft{background:var(--soft)}
.opt{display:flex;gap:18px;align-items:center;background:#fff;border:2px solid color-mix(in srgb,var(--c) 30%%,transparent);border-radius:18px}
.opt b{display:inline-grid;place-items:center;flex:none;border-radius:50%%;background:var(--c);color:#fff;font-weight:500}
.dots{display:flex;gap:10px}.dots i{width:12px;height:12px;border-radius:50%%;background:currentColor;opacity:.3}.dots i.on{opacity:1}
""" % (font("source-serif-4-latin-600-normal.woff2"), font("source-serif-4-latin-400-italic.woff2"),
       font("ibm-plex-sans-latin-400-normal.woff2"), font("ibm-plex-sans-latin-500-normal.woff2"),
       INK, PAPER, MUTED)

FIT = """
document.querySelectorAll('.fit').forEach(function(el){
 var s=parseFloat(el.dataset.max), floor=parseFloat(el.dataset.min), mx=parseFloat(el.dataset.h);
 el.style.fontSize=s+'px'; el.style.maxHeight=mx+'px';
 while(el.scrollHeight>mx && s>floor){s-=1; el.style.fontSize=s+'px';}
});
"""

e = html.escape

def fit(tag, cls, text, mx, mn, h, style=""):
    return '<%s class="fit %s" data-max="%d" data-min="%d" data-h="%d" style="%s">%s</%s>' % (tag, cls, mx, mn, h, style, e(text), tag)

def dots(i, n):
    return '<div class="dots">' + "".join('<i class="%s"></i>' % ("on" if k == i else "") for k in range(n)) + "</div>"

# ---- link preview, 1200x630 -------------------------------------------------
def og(p, g, s, n):
    return f"""<div class="c" style="width:1200px;height:630px;--c:{s['c']};--soft:{s['soft']}">
<div class="band" style="height:14px"></div>
<div style="flex:1;display:flex;flex-direction:column;padding:44px 72px 0">
 <div class="row"><span class="chip" style="font-size:21px;padding:8px 18px">{e(g['concept'])}</span>
 <span class="muted" style="font-size:20px;font-weight:500">{e(s['name'])}, essay {n}</span></div>
 <div style="flex:1;display:flex;flex-direction:column;justify-content:center">
 {fit('h1','serif',p['title'],76,46,250,'margin-top:8px')}
 <div style="display:flex;gap:18px;margin-top:22px;max-width:1000px">
  <div style="width:5px;border-radius:3px;background:var(--c);flex:none"></div>
  {fit('p','',g['takeaway'],29,21,124,'line-height:1.4;color:#2a2f35;flex:1')}
 </div></div></div>
<div class="row" style="padding:22px 72px;border-top:1.5px solid #e2e4e6;font-size:21px">
 <span><span class="brand" style="font-size:25px">Dr Genie</span><span class="muted">&nbsp;&nbsp;Health economist, University of Newcastle</span></span>
 <span style="font-weight:500;color:var(--c)">mesfingenie.com</span></div></div>"""

# ---- square card, 1080x1080 --------------------------------------------------
def sq(p, g, s, n):
    return f"""<div class="c" style="width:1080px;height:1080px;--c:{s['c']};--soft:{s['soft']}">
<div class="band" style="height:560px;padding:64px 76px 50px;display:flex;flex-direction:column">
 <div class="row" style="font-size:25px"><span class="brand" style="font-size:32px">Dr Genie</span><span style="opacity:.8;font-weight:500">{e(s['name'])}</span></div>
 <div style="flex:1;display:flex;align-items:flex-end">{fit('h1','serif',g['hook'],86,52,370,'color:#fff')}</div></div>
<div style="flex:1;padding:46px 76px 0;display:flex;flex-direction:column">
 <div><span class="chip" style="font-size:24px;padding:9px 20px">{e(g['concept'])}</span></div>
 {fit('p','',g['takeaway'],46,28,240,'margin-top:26px;line-height:1.38;color:#23282d')}
</div>
<div class="row" style="padding:0 76px 54px;font-size:24px">
 <span class="muted">Essay {n}. The full answer is in the essay.</span><span style="font-weight:500;color:var(--c)">mesfingenie.com</span></div></div>"""

# ---- carousel, 1080x1350 -----------------------------------------------------
def slides(p, g, s, n):
    S = []
    poll = g.get("poll")
    total = 5 if poll else 4
    top = lambda i, dark: (f'<div class="row" style="font-size:24px;{"color:#fff" if dark else ""}">'
                           f'<span class="brand" style="font-size:30px">Dr Genie</span>{dots(i, total)}</div>')
    # 1. the question
    S.append(f"""<div class="c band" style="width:1080px;height:1350px;padding:70px 80px;--c:{s['c']}">
{top(0, True)}
<div style="flex:1;display:flex;flex-direction:column;justify-content:center">
 <span style="font-size:27px;font-weight:500;opacity:.85;margin-bottom:28px">{e(s['name'])}</span>
 {fit('h1','serif',g['hook'],104,60,640,'color:#fff')}</div>
<div class="row" style="font-size:26px"><span class="chip" style="background:#fff;color:{s['c']};font-size:25px;padding:10px 22px">{e(g['concept'])}</span>
<span style="opacity:.85">Swipe</span></div></div>""")
    if poll:
        letters = "ABCD"
        opts = "".join(f'<div class="opt" style="padding:26px 30px;margin-top:20px;font-size:34px"><b style="width:56px;height:56px;font-size:28px">{letters[i]}</b>{e(o)}</div>'
                       for i, o in enumerate(poll["options"]))
        S.append(f"""<div class="c soft" style="width:1080px;height:1350px;padding:70px 80px;--c:{s['c']};--soft:{s['soft']}">
{top(1, False)}
<div style="flex:1;display:flex;flex-direction:column;justify-content:center">
 <span style="font-size:27px;font-weight:500;color:{s['c']};margin-bottom:24px">Quick question</span>
 {fit('h2','serif',poll['q'],64,40,420)}
 <div style="margin-top:30px">{opts}</div></div>
<p class="muted" style="font-size:26px">Pick one before you swipe. Then tell me in the comments.</p></div>""")
        S.append(f"""<div class="c" style="width:1080px;height:1350px;padding:70px 80px;--c:{s['c']}">
{top(2, False)}
<div style="flex:1;display:flex;flex-direction:column;justify-content:center">
 <span style="font-size:27px;font-weight:500;color:{s['c']};margin-bottom:24px">What most people do</span>
 {fit('p','serif',poll['reveal'],72,44,760)}</div>
<p class="muted" style="font-size:26px">From the research behind the essay.</p></div>""")
    else:
        S.append(f"""<div class="c" style="width:1080px;height:1350px;padding:70px 80px;--c:{s['c']}">
{top(1, False)}
<div style="flex:1;display:flex;flex-direction:column;justify-content:center">
 <span style="font-size:27px;font-weight:500;color:{s['c']};margin-bottom:24px">{e(p['title'])}</span>
 {fit('p','serif',p['description'],70,42,780)}</div></div>""")
    i = len(S)
    S.append(f"""<div class="c soft" style="width:1080px;height:1350px;padding:70px 80px;--c:{s['c']};--soft:{s['soft']}">
{top(i, False)}
<div style="flex:1;display:flex;flex-direction:column;justify-content:center">
 <span class="chip" style="align-self:flex-start;font-size:28px;padding:12px 26px">{e(g['concept'])}</span>
 <span style="font-size:27px;font-weight:500;color:{s['c']};margin:44px 0 20px">In one line</span>
 {fit('p','serif',g['takeaway'],76,46,640)}</div></div>""")
    i += 1
    S.append(f"""<div class="c band" style="width:1080px;height:1350px;padding:70px 80px;--c:{s['c']}">
{top(i, True)}
<div style="flex:1;display:flex;flex-direction:column;justify-content:center">
 <span style="font-size:27px;font-weight:500;opacity:.85;margin-bottom:24px">Your turn</span>
 {fit('h2','serif',g['ask'],92,54,520,'color:#fff')}
 <p style="font-size:32px;margin-top:40px;opacity:.9">Tell me in the comments.</p></div>
<div style="border-top:2px solid rgba(255,255,255,.3);padding-top:30px;font-size:27px">
 <p style="font-weight:500">Full essay: {e(p['title'])}</p>
 <p style="opacity:.8;margin-top:8px">mesfingenie.com/blog &nbsp;&nbsp;Link in bio</p></div></div>""")
    return S

def shoot(page, inner, path):
    page.set_content("<!DOCTYPE html><html><head><meta charset='utf-8'><style>%s</style></head><body>%s</body></html>" % (CSS, inner))
    page.evaluate("document.fonts.ready")
    page.add_script_tag(content=FIT)
    page.wait_for_timeout(40)
    page.locator(".c").first.screenshot(path=str(path))

# ---- captions ---------------------------------------------------------------
def captions(p, g, s):
    url = f"{SITE}/blog/posts/{p['slug']}/"
    middle = g["poll"]["reveal"] if g.get("poll") else p["description"]
    tag = "#" + re.sub(r"[^a-z]", "", g["concept"].lower())
    body = middle if g.get("poll") else f"{middle}\n\n{g['takeaway']}"
    ig = f"{g['hook']}\n\n{body}\n\n{g['ask']} Tell me in the comments.\n\nThe full essay is at the link in my bio.\n\n{tag} {s['tags']}"
    fb = f"{g['hook']}\n\n{p['description']}\n\n{g['ask']}\n\n{url}"
    li = f"{g['hook']}\n\n{p['description']}\n\n{g['takeaway']}\n\n{g['ask']}\n\nFull essay: {url}\n\n{s['tags']}"
    x = f"{g['hook']} {url}"
    if len(x) > 280:
        x = g["hook"][: 270 - len(url)] + " " + url
    return dict(instagram=ig, facebook=fb, linkedin=li, x=x)

def alt_texts(p, g):
    a = [f"Slide 1. {g['hook']} Topic: {g['concept']}."]
    if g.get("poll"):
        a.append("Slide 2. Quick question: " + g["poll"]["q"] + " Options: " + "; ".join(g["poll"]["options"]) + ".")
        a.append("Slide 3. What most people do: " + g["poll"]["reveal"])
    else:
        a.append("Slide 2. " + p["description"])
    a.append(f"Slide {len(a)+1}. {g['concept']}. In one line: {g['takeaway']}")
    a.append(f"Slide {len(a)+1}. Your turn: {g['ask']} Full essay: {p['title']}, at mesfingenie.com.")
    return a

KIT_PAGE = """<!DOCTYPE html><html lang="en-AU"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Essay social kit</title><style>
body{font:15px/1.55 system-ui,-apple-system,"Segoe UI",sans-serif;color:#15181b;margin:0;background:#f4f5f3}
header{padding:28px 24px 8px;max-width:1100px;margin:0 auto}h1{font-size:26px;margin:0 0 6px}header p{margin:0;color:#5b636b;max-width:70ch}
main{max-width:1100px;margin:0 auto;padding:8px 24px 60px}
.e{background:#fff;border:1px solid #e3e5e8;border-radius:12px;padding:20px;margin:18px 0}
.e h2{font-size:19px;margin:0 0 4px}.meta{color:#5b636b;font-size:13px;margin:0 0 12px}
.strip{display:flex;gap:8px;overflow-x:auto;padding-bottom:6px}.strip img{height:220px;border-radius:6px;border:1px solid #e3e5e8}
.caps{display:grid;grid-template-columns:repeat(auto-fit,minmax(240px,1fr));gap:10px;margin-top:12px}
.cap{border:1px solid #e3e5e8;border-radius:8px;padding:10px}.cap b{font-size:13px}
.cap pre{white-space:pre-wrap;font:13px/1.5 inherit;margin:6px 0;max-height:160px;overflow:auto}
button{font:inherit;font-size:13px;border:1px solid #1c5a4f;color:#1c5a4f;background:#fff;border-radius:6px;padding:4px 10px;cursor:pointer}
a{color:#1c5a4f}
</style></head><body><header><h1>Essay social kit</h1>
<p>One folder per essay: carousel slides for Instagram and Facebook (4:5), a square card, a link preview, captions and alt text. Post the slides in order as one carousel. Answer the first comments within the hour; that is when a post is most likely to travel. The plan in posting-plan.csv spaces the essays three a week.</p></header><main>
%s
</main><script>
document.addEventListener('click',function(e){var b=e.target.closest('button[data-c]');if(!b)return;
var t=document.getElementById(b.dataset.c).textContent;navigator.clipboard.writeText(t).then(function(){var w=b.textContent;b.textContent='Copied';setTimeout(function(){b.textContent=w},1400)})});
</script></body></html>"""

def main(args):
    only = None; kit = None
    if "--kit" in args:
        kit = pathlib.Path(args[args.index("--kit") + 1]).resolve()
        args = [a for a in args if a not in ("--kit", str(args[args.index("--kit") + 1]))]
    if args: only = args[0]
    posts = json.load(open(ROOT / "assets/posts.json", encoding="utf-8"))
    eng = json.load(open(ROOT / "assets/engage.json", encoding="utf-8"))
    order = {p["slug"]: i + 1 for i, p in enumerate(sorted(posts, key=lambda p: p["date"]))}
    OUT.mkdir(parents=True, exist_ok=True)
    blocks = []; plan = []
    if kit:
        shutil.rmtree(kit, ignore_errors=True); kit.mkdir(parents=True)
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        page = b.new_page(viewport={"width": 1200, "height": 1400})
        for p in sorted(posts, key=lambda p: p["date"], reverse=True):
            if only and p["slug"] != only: continue
            g = eng.get(p["slug"])
            if not g: print("no engage.json entry, skipped:", p["slug"]); continue
            s = SERIES.get(p["topic"], SERIES["Everyday"]); n = order[p["slug"]]
            shoot(page, og(p, g, s, n), OUT / f"{p['slug']}-og.png")
            shoot(page, sq(p, g, s, n), OUT / f"{p['slug']}-sq.png")
            print("cards", p["slug"])
            if kit:
                d = kit / p["slug"]; d.mkdir()
                files = []
                for i, inner in enumerate(slides(p, g, s, n), 1):
                    f = d / f"slide-{i}.png"; shoot(page, inner, f); files.append(f.name)
                shutil.copy(OUT / f"{p['slug']}-sq.png", d / "square-card.png")
                shutil.copy(OUT / f"{p['slug']}-og.png", d / "link-preview.png")
                cap = captions(p, g, s)
                for k, v in cap.items(): (d / f"caption-{k}.txt").write_text(v + "\n", encoding="utf-8")
                (d / "alt-text.txt").write_text("\n\n".join(alt_texts(p, g)) + "\n", encoding="utf-8")
                plan.append(p)
                cid = p["slug"]
                caps = "".join(f'<div class="cap"><b>{k.title() if k != "x" else "X"}</b> <button data-c="{cid}-{k}">Copy</button><pre id="{cid}-{k}">{html.escape(v)}</pre></div>' for k, v in cap.items())
                imgs = "".join(f'<img src="{cid}/{f}" alt="">' for f in files)
                blocks.append(f'<section class="e"><h2>{html.escape(p["title"])}</h2><p class="meta">Essay {n}. {html.escape(g["concept"])}. <a href="{SITE}/blog/posts/{cid}/">Read on the site</a>. Folder: {cid}/</p><div class="strip">{imgs}</div><div class="caps">{caps}</div></section>')
        b.close()
    if kit:
        (kit / "kit.html").write_text(KIT_PAGE % "\n".join(blocks), encoding="utf-8")
        day = datetime.date.today()
        while day.weekday() != 0: day += datetime.timedelta(days=1)
        slots = []
        while len(slots) < len(plan):
            for off in (0, 2, 4): slots.append(day + datetime.timedelta(days=off))
            day += datetime.timedelta(days=7)
        # Lead with the most question-shaped everyday essays, then alternate series.
        ranked = sorted(plan, key=lambda p: p["date"], reverse=True)
        ranked.sort(key=lambda p: (0 if eng[p["slug"]].get("poll") else 1, 0 if p["topic"] != "Methods" else 1))
        with open(kit / "posting-plan.csv", "w", newline="", encoding="utf-8") as fh:
            w = csv.writer(fh); w.writerow(["date", "essay", "folder", "concept", "link"])
            for d, p in zip(slots, ranked):
                w.writerow([d.isoformat(), p["title"], p["slug"], eng[p["slug"]]["concept"], f"{SITE}/blog/posts/{p['slug']}/"])
        print("kit written to", kit)

if __name__ == "__main__":
    main(sys.argv[1:])
