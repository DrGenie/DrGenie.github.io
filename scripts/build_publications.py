"""Build the papers panel of the Research page (research/_papers.qmd) from
assets/publications.json and assets/conference-abstracts.json.

Runs automatically before every render (pre-render in _quarto.yml). To add a
paper, add an entry to assets/publications.json and commit.
"""
import json, re, collections, pathlib, html

ROOT = pathlib.Path(__file__).resolve().parents[1]
pubs = json.load(open(ROOT / "assets/publications.json", encoding="utf-8"))
abst = json.load(open(ROOT / "assets/conference-abstracts.json", encoding="utf-8"))
TOPIC = {"preference": "preferences", "public-health": "public-health", "other": "other"}
OPEN_YEARS = 2

def names(raw):
    return [n.strip() for n in re.split(r";\s*", re.sub(r"</?strong>", "", html.unescape(raw or ""))) if n.strip()]

def authors(raw):
    n = names(raw)
    if not n: return ""
    if len(n) <= 3: return '<p class="au-static">%s</p>' % "; ".join(n)
    return ('<details class="au"><summary>%s <span class="au-more">and %d others</span></summary>'
            '<span class="au-full">%s</span></details>' % ("; ".join(n[:2]), len(n) - 2, "; ".join(n)))

def cite_text(year, title, au, venue, url):
    n = names(au)
    who = (", ".join(n[:3]) + (" et al." if len(n) > 3 else "")) if n else ""
    plain = re.sub(r"<[^>]+>", "", html.unescape(f"{who} ({year}). {title}. {venue}. {url}")).replace("..", ".")
    return html.escape(plain, quote=True)

def rec(year, title, au, venue, url, topic):
    out = ['<li class="rec" data-topic="%s">' % topic, '<div class="rec-year">%s</div>' % year,
           '<div class="rec-body">', '<p class="rec-title">%s</p>' % title]
    a = authors(au)
    if a: out.append(a)
    if venue: out.append('<p class="rec-venue">%s</p>' % venue)
    links = []
    if url: links.append('<a href="%s">%s</a>' % (url, "DOI" if "doi.org" in url else "Link"))
    links.append('<button type="button" class="cite" data-cite="%s">Cite</button>' % cite_text(year, title, au, venue, url))
    out.append('<p class="rec-links">%s</p>' % "".join(links))
    return "".join(out + ["</div>", "</li>"])

venue = lambda p: p.get("journal", "") + (", " + p["citation_detail"] if p.get("citation_detail") else "")
link = lambda p: p.get("doi_url") or p.get("url") or ""
entry = lambda p: rec(p["year"], p["title"], p.get("authors_html", ""), venue(p), link(p), TOPIC.get(p.get("field"), "other"))

groups = collections.defaultdict(list)
for p in pubs: groups[p.get("type", "journal")].append(p)
for g in groups.values(): g.sort(key=lambda p: (p.get("sort_date") or f"{p['year']}-01"), reverse=True)
journal, working, other = groups["journal"], groups["working"], groups["chapter"] + groups["data"]
by_year = collections.OrderedDict()
for p in journal: by_year.setdefault(str(p["year"]), []).append(p)

h = ['```{=html}',
     '<div class="papers-tools">',
     '<input type="search" id="papers-search" class="papers-search" placeholder="Search %d journal articles" aria-label="Search papers">' % len(journal),
     '<div class="filter" id="paper-filter">'
     '<button type="button" data-filter="all" aria-pressed="true">All</button>'
     '<button type="button" data-filter="preferences" aria-pressed="false">Preferences</button>'
     '<button type="button" data-filter="public-health" aria-pressed="false">Public health</button>'
     '<button type="button" data-filter="other" aria-pressed="false">Other</button></div>',
     '</div>']
for i, (yr, items) in enumerate(by_year.items()):
    if i < OPEN_YEARS:
        h.append('<h3 class="yr">%s</h3><ul class="rec-list">%s</ul>' % (yr, "".join(entry(p) for p in items)))
    else:
        h.append('<details class="sec yr-sec"><summary>%s <span class="sec-n">%d</span></summary><ul class="rec-list">%s</ul></details>'
                 % (yr, len(items), "".join(entry(p) for p in items)))

def group(title, items, render):
    return ('<details class="sec grp"><summary>%s <span class="sec-n">%d</span></summary><ul class="rec-list">%s</ul></details>'
            % (title, len(items), "".join(render(x) for x in items)))

h.append('<h3 class="yr">Other outputs</h3>')
h.append(group("Working papers and preprints", working, entry))
h.append(group("Book chapters and datasets", other, entry))
h.append(group("Conference abstracts", sorted(abst, key=lambda a: a["year"], reverse=True),
               lambda a: rec(a["year"], a["title"], a["authors"], a["venue"], a["url"], "abstract")))
h.append('<p class="note papers-foot"><a href="/assets/publications.bib">All citations as BibTeX</a>. Paywalled and you want a copy? <a href="mailto:mesfin.genie@newcastle.edu.au">Email me</a>.</p>')
h.append('```')
out = ROOT / "research" / "_papers.qmd"
out.parent.mkdir(exist_ok=True)
out.write_text("\n".join(h) + "\n", encoding="utf-8")
(ROOT / "assets" / "papers-count.txt").write_text(str(len(journal)), encoding="utf-8")
print(f"[papers] {len(journal)} journal, {len(working)} working, {len(other)} chapters/data, {len(abst)} abstracts")

# Homepage: the three newest journal articles, so the front page updates itself.
latest = "".join('<li><a href="%s">%s</a><span class="pl-meta">%s, %s</span></li>'
                 % (link(p), p["title"], p.get("journal", ""), p["year"]) for p in journal[:3])
(ROOT / "research" / "_latest.qmd").write_text(
    '```{=html}\n<ul class="plain-list">%s</ul>\n```\n' % latest, encoding="utf-8")

# Teaching page: the five newest essays, from assets/posts.json.
posts = sorted(json.load(open(ROOT / "assets/posts.json", encoding="utf-8")), key=lambda p: p["date"], reverse=True)
ess = "".join('<li><a href="/blog/posts/%s/">%s</a></li>' % (p["slug"], p["title"]) for p in posts[:5])
(ROOT / "teaching").mkdir(exist_ok=True)
(ROOT / "teaching" / "_essays.qmd").write_text(
    '```{=html}\n<ul class="plain-list">%s</ul>\n<p class="more-link"><a href="/blog/">All %d essays</a></p>\n```\n'
    % (ess, len(posts)), encoding="utf-8")

# Essays page: the full list with topic filters, newest first.
import datetime
TOPICS = ["Everyday", "Health and policy", "Methods"]
key = lambda t: t.lower().replace(" ", "-")
rows = []
for p in posts:
    d = datetime.date.fromisoformat(p["date"])
    rows.append('<li class="es" data-topic="%s"><a class="es-title" href="/blog/posts/%s/">%s</a>'
                '<p class="es-desc">%s</p><p class="es-meta"><span>%s</span><span>%s</span></p></li>'
                % (key(p["topic"]), p["slug"], p["title"], p["description"], d.strftime("%B %Y"), p["topic"]))
chips = '<button type="button" data-t="all" aria-pressed="true">All <span>%d</span></button>' % len(posts) + "".join(
    '<button type="button" data-t="%s" aria-pressed="false">%s <span>%d</span></button>'
    % (key(t), t, sum(p["topic"] == t for p in posts)) for t in TOPICS)
top = posts[0]
lead = ('<a class="es-lead" href="/blog/posts/%s/"><img src="/assets/social/%s-og.png" alt="" width="1200" height="630" loading="eager">'
        '<span class="es-lead-k">Latest</span><span class="es-lead-t">%s</span><span class="es-lead-d">%s</span></a>\n'
        % (top["slug"], top["slug"], top["title"], top["description"]))
(ROOT / "blog" / "_list.qmd").write_text(
    '```{=html}\n' + lead + '<div class="es-tools"><div class="es-chips" role="group" aria-label="Filter essays by topic">%s</div>'
    '<input type="search" id="es-search" placeholder="Search essays" aria-label="Search essays"></div>\n'
    '<ul class="es-list" id="es-list">\n%s\n</ul>\n<p class="note" id="es-none" hidden>No essay matches. Try another word.</p>\n```\n'
    % (chips, "\n".join(rows)), encoding="utf-8")
