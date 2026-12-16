"""Post-render: write each essay's quick question and closing prompt into the
page itself, from assets/engage.json, so nothing jumps around while the page
loads. The buttons are wired up by _includes/scripts.html.
"""
import html, json, os, pathlib, re

ROOT = pathlib.Path(__file__).resolve().parents[1]
OUT = pathlib.Path(os.environ.get("QUARTO_PROJECT_OUTPUT_DIR", ROOT / "_site"))
if not OUT.is_absolute():
    OUT = ROOT / OUT
eng = json.load(open(ROOT / "assets/engage.json", encoding="utf-8"))
posts = {p["slug"]: p for p in json.load(open(ROOT / "assets/posts.json", encoding="utf-8"))}
e = html.escape
n = 0
for slug, g in eng.items():
    f = OUT / "blog" / "posts" / slug / "index.html"
    if not f.exists():
        continue
    s = f.read_text(encoding="utf-8")
    if 'class="poll"' in s or 'class="your-turn"' in s:
        continue
    if g.get("poll"):
        p = g["poll"]
        opts = "".join('<button type="button" data-i="%d" aria-pressed="false">%s</button>' % (i, e(o)) for i, o in enumerate(p["options"]))
        poll = ('<section class="poll" aria-label="Quick question"><p class="poll-k">Before you read</p>'
                '<p class="poll-q">%s</p><div class="poll-opts">%s</div>'
                '<p class="poll-r" hidden><span>%s</span> <a href="#main-start">Read why</a></p></section>'
                '<span id="main-start"></span>' % (e(p["q"]), opts, e(p["reveal"])))
        s = re.sub(r'(<header id="title-block-header".*?</header>)', lambda m: m.group(1) + poll, s, count=1, flags=re.S)
    p0 = posts.get(slug)
    if p0:
        body = re.sub(r"<[^>]+>", " ", s.split('id="title-block-header"', 1)[-1].split('class="share"', 1)[0])
        mins = max(1, -(-len(body.split()) // 220))
        key = p0["topic"].lower().replace(" ", "-")
        meta = ('<div class="em-topic"><a href="/blog/?topic=%s">%s</a></div><div class="em-rt">%d min read</div>' % (key, e(p0["topic"]), mins))
        s = s.replace('<div class="quarto-title-meta">', '<div class="quarto-title-meta">' + meta, 1)
    end = ('<section class="your-turn"><p class="yt-line"><span class="yt-k">In one line</span>%s</p>'
           '<p class="yt-ask"><span class="yt-k">Your turn</span>%s</p></section>' % (e(g["takeaway"]), e(g["ask"])))
    s = re.sub(r'<div class="share" data-share(="")?>', lambda m: end + '<div class="share" data-share="" data-hook="%s">' % e(g["hook"], quote=True), s, count=1)
    f.write_text(s, encoding="utf-8")
    n += 1
print(f"[engage] {n} essays given a question and a closing prompt")
