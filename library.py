#!/usr/bin/env python3
"""知识库生成器：把 libdata/*.txt 里的词条生成 /library/ 下的静态页面。
由 build.py 调用，样式沿用站点模板。纯标准库。

数据文件格式（一个词条以 ## 开头，字段用 | 分隔，之后每行一段正文）：

    ## slug | Title | Tag
    One-line summary used for lists and meta description.
    First paragraph.
    Second paragraph.

daily 专用：## 001 | Theme / 第一行是金句 / 第二行是短注。
path 专用：tag 写阶段名，正文里可用 @ 开头的行挂推荐词条（section/slug）。
"""
import glob, html, os, re

SEC = [
    ("biases",    "Cognitive Biases",    "The systematic shortcuts your mind takes, and what each one costs you."),
    ("concepts",  "Psychology Concepts", "The ideas behind anxiety, overthinking and self-criticism, in plain English."),
    ("symptoms",  "Symptom Index",       "Name what you are feeling, then open the entry that explains it. Nothing here is a diagnosis; new, severe or one-sided physical symptoms should be checked by a doctor first."),
    ("exercises", "Practice Library",    "Short, concrete practices you can run today, most under ten minutes."),
    ("reframe",   "Reframe Cards",       "A catastrophizing thought, and a steadier one to set beside it."),
    ("scenarios", "Situation First Aid", "What to do in the first ten minutes of a specific situation."),
    ("faq",       "Questions",           "The questions readers actually send, answered directly."),
    ("tools",     "Micro Tools",         "Self-checks and five-minute instruments, no sign-up needed."),
    ("sleep",     "Sleep Guide",          "Why sleep breaks under stress, and what actually repairs it."),
    ("work",      "Work & Career",        "Pressure, performance and the specific fears that come with a job."),
    ("relationships", "Relationships",    "Closeness, conflict and the patterns that repeat with different people."),
    ("students",  "Students",             "Study pressure, exams and the specific fears of being at university."),
    ("parents",   "New Parents",          "The first years, the intrusive thoughts, and the guilt nobody warns you about."),
    ("caregivers", "Caregivers",          "Caring for someone else without disappearing in the process."),
    ("freelancers", "Freelancers",        "Irregular income, no boss, and the anxiety that comes with both."),
]
SEC_TITLE = {k: t for k, t, _ in SEC}
SEC_DESC = {k: d for k, _, d in SEC}
SEC_TITLE["daily"] = "365 Mindfulness Cards"
SEC_DESC["daily"] = "One sentence a day, with a note on how to use it."
SEC_TITLE["path"] = "Growth Roadmap"
SEC_DESC["path"] = "A five-stage reading order through the library."

E = html.escape


def _read(key):
    items = []
    for p in sorted(glob.glob(f"libdata/{key}*.txt")):
        txt = open(p, encoding="utf-8").read().replace("\r\n", "\n")
        for block in re.split(r"^## ", txt, flags=re.M):
            block = block.strip()
            if not block:
                continue
            lines = [l.rstrip() for l in block.split("\n")]
            head = [x.strip() for x in lines[0].split("|")]
            if len(head) < 2:
                raise SystemExit(f"{p}: 头部字段不足 -> {lines[0]}")
            if len(head) == 2:
                head.append("")
            slug, title, tag = head[0], head[1], head[2]
            rest = [l.strip() for l in lines[1:] if l.strip()]
            items.append(dict(slug=slug, title=title, tag=tag,
                              short=rest[0] if rest else "", paras=rest[1:]))
    return items


def _page(path, title, body, desc, site_url, site_name, disclaimer, og="article"):
    depth = path.count("/")
    pre = "../" * depth
    full = f"{title} · {site_name}" if title else site_name
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{E(full)}</title><meta name="description" content="{E(desc)}">
<link rel="canonical" href="{site_url}/{path}">
<meta property="og:type" content="{og}"><meta property="og:title" content="{E(full)}">
<meta property="og:description" content="{E(desc)}"><meta property="og:url" content="{site_url}/{path}">
<meta property="og:site_name" content="{E(site_name)}"><meta property="og:locale" content="en_US">
<meta name="twitter:card" content="summary">
<link rel="stylesheet" href="{pre}style.css"></head><body>
<header class="top"><a class="brand" href="{pre}index.html">{E(site_name)}</a>
<nav><a href="{pre}library/index.html">Library</a><a href="{pre}articles.html">Articles</a>
<a href="{pre}index.html#book">Ebook</a><a href="{pre}index.html#coaching">1-on-1</a>
<a class="lang" href="{pre}zh/index.html">中文</a></nav></header>
<main>{body}</main>
<footer><p>{E(disclaimer)}</p><p>© {E(site_name)}</p></footer></body></html>"""


def build_all(docs="docs", site_url="", site_name="White Cloud", disclaimer="", cta_html="", today=""):
    out = []
    DATA = {k: _read(k) for k, _, _ in SEC}
    try:
        DAILY = _read("daily")
    except Exception:
        DAILY = []
    try:
        PATH = _read("path")
    except Exception:
        PATH = []

    reg = {}
    for k, items in DATA.items():
        for it in items:
            reg[f"{k}/{it['slug']}"] = (it["title"], f"library/{k}/{it['slug']}.html")

    def render(paras):
        """普通段落渲染成 <p>；以 > 开头的连续行合并成有序步骤列表。"""
        out, steps = [], []
        for p in paras:
            if p.startswith(">"):
                steps.append(p[1:].strip())
                continue
            if steps:
                out.append("<ol>" + "".join(f"<li>{E(s)}</li>" for s in steps) + "</ol>")
                steps = []
            out.append(f"<p>{E(p)}</p>")
        if steps:
            out.append("<ol>" + "".join(f"<li>{E(s)}</li>" for s in steps) + "</ol>")
        return "".join(out)

    def w(path, title, body, desc, og="article"):
        full = os.path.join(docs, path)
        os.makedirs(os.path.dirname(full), exist_ok=True)
        open(full, "w", encoding="utf-8").write(
            _page(path, title, body, desc, site_url, site_name, disclaimer, og))
        out.append(path)

    def crumb(key, name=None):
        parts = [f'<a href="../../index.html">Library</a>',
                 f'<a href="index.html">{E(SEC_TITLE[key])}</a>']
        if name:
            parts.append(E(name))
        return '<p class="crumb">' + " / ".join(parts) + "</p>"

    # ---------- 各板块 ----------
    for key, title, intro in SEC:
        items = DATA[key]
        if not items:
            continue
        tags = []
        for it in items:
            if it["tag"] and it["tag"] not in tags:
                tags.append(it["tag"])
        body = [f'<p class="crumb"><a href="../index.html">Library</a></p>',
                f"<h1>{E(title)}</h1>",
                f'<p class="meta">{len(items)} entries</p>',
                f"<p>{E(intro)}</p>"]
        if len(tags) > 1:
            body.append('<p class="chips">' + "".join(
                f'<a href="#{re.sub(r"[^a-z0-9]+", "-", t.lower()).strip("-")}">{E(t)}</a>' for t in tags) + "</p>")
        groups = [(t, [i for i in items if i["tag"] == t]) for t in tags] if len(tags) > 1 else [("", items)]
        for t, group in groups:
            if t:
                body.append(f'<h2 class="sec" id="{re.sub(r"[^a-z0-9]+", "-", t.lower()).strip("-")}">{E(t)}</h2>')
            body.append('<ul class="list">')
            for it in group:
                body.append(f'<li><a href="{it["slug"]}.html"><strong>{E(it["title"])}</strong>'
                            f'<span>{E(it["short"])}</span></a></li>')
            body.append("</ul>")
        body.append(cta_html)
        w(f"library/{key}/index.html", title, "".join(body), intro, og="website")

        for i, it in enumerate(items):
            prev = f'<a href="{items[i-1]["slug"]}.html">← {E(items[i-1]["title"])}</a>' if i else "<span></span>"
            nxt = f'<a href="{items[i+1]["slug"]}.html">{E(items[i+1]["title"])} →</a>' if i < len(items) - 1 else "<span></span>"
            body = [crumb(key, it["title"]), f"<h1>{E(it['title'])}</h1>"]
            if it["tag"]:
                body.append(f'<p class="meta">{E(it["tag"])}</p>')
            body.append("<article>" + render(it["paras"]) + "</article>")
            sib = [x for x in items if x["tag"] == it["tag"] and x["slug"] != it["slug"]][:6]
            if sib:
                body.append('<h2 class="sec">Related</h2><ul class="list">' + "".join(
                    f'<li><a href="{x["slug"]}.html"><strong>{E(x["title"])}</strong>'
                    f'<span>{E(x["short"])}</span></a></li>' for x in sib) + "</ul>")
            body.append(cta_html)
            body.append(f'<nav class="pn">{prev}{nxt}</nav>')
            w(f"library/{key}/{it['slug']}.html", it["title"], "".join(body), it["short"])

    # ---------- 365 金句 ----------
    if DAILY:
        body = ['<p class="crumb"><a href="../index.html">Library</a></p>',
                "<h1>365 Mindfulness Cards</h1>",
                f'<p class="meta">{len(DAILY)} cards</p>',
                f"<p>{E(SEC_DESC['daily'])}</p>"]
        for chunk in range(0, len(DAILY), 30):
            part = DAILY[chunk:chunk + 30]
            body.append(f'<h2 class="sec">Card {part[0]["slug"]}–{part[-1]["slug"]}</h2><ul class="list">')
            for d in part:
                body.append(f'<li><a href="{d["slug"]}.html"><strong>{E(d["title"])}</strong>'
                            f'<span>{E(d["paras"][0] if d["paras"] else "")}</span></a></li>')
            body.append("</ul>")
        body.append(cta_html)
        w("library/daily/index.html", SEC_TITLE["daily"], "".join(body), SEC_DESC["daily"], og="website")
        for i, d in enumerate(DAILY):
            prev = f'<a href="{DAILY[i-1]["slug"]}.html">← Card {DAILY[i-1]["slug"]}</a>' if i else "<span></span>"
            nxt = f'<a href="{DAILY[i+1]["slug"]}.html">Card {DAILY[i+1]["slug"]} →</a>' if i < len(DAILY) - 1 else "<span></span>"
            quote = d["paras"][0] if d["paras"] else ""
            note = d["paras"][1] if len(d["paras"]) > 1 else ""
            body = [crumb("daily", f"Card {d['slug']}"),
                    f"<h1>{E(d['title'])}</h1>",
                    f'<p class="meta">Card {d["slug"]} · 365 Mindfulness Cards</p>',
                    f'<p class="quote">{E(quote)}</p>',
                    f"<article><p>{E(note)}</p></article>" if note else "",
                    cta_html,
                    f'<nav class="pn">{prev}{nxt}</nav>']
            w(f"library/daily/{d['slug']}.html", f"Card {d['slug']} · {d['title']}", "".join(body), quote)

    # ---------- 成长路线图 ----------
    if PATH:
        body = ['<p class="crumb"><a href="../index.html">Library</a></p>',
                "<h1>Growth Roadmap</h1>",
                '<p class="meta">A five-stage order to read the library in</p>',
                '<p>Most people do not need more information. They need the right idea at the right moment. '
                'These five stages are ordered by what usually has to come first.</p>']
        for st in PATH:
            body.append(f'<h2 class="sec">{E(st["title"])}</h2>')
            body.append("<article>" + "".join(f"<p>{E(p)}</p>" for p in st["paras"] if not p.startswith("@")) + "</article>")
            links = []
            for p in st["paras"]:
                if p.startswith("@"):
                    for ref in p[1:].split(","):
                        ref = ref.strip()
                        if ref in reg:
                            t, href = reg[ref]
                            links.append(f'<a href="../../{href}">{E(t)}</a>')
            if links:
                body.append('<p class="chips">' + "".join(links) + "</p>")
        body.append(cta_html)
        w("library/path/index.html", "Growth Roadmap", "".join(body),
          "A five-stage reading order through the White Cloud library.")

    # ---------- A-Z ----------
    allent = []
    for k, items in DATA.items():
        for it in items:
            allent.append((it["title"], k, it["slug"], it["short"]))
    allent.sort(key=lambda x: x[0].lower())
    letters = {}
    for t, k, s, short in allent:
        letters.setdefault(t[0].upper(), []).append((t, k, s, short))
    body = ['<p class="crumb"><a href="../../index.html">Library</a></p>',
            "<h1>A–Z Index</h1>",
            f'<p class="meta">{len(allent)} entries across {len(DATA)} sections</p>',
            '<p class="chips">' + "".join(f'<a href="#{l}">{l}</a>' for l in sorted(letters)) + "</p>"]
    for L in sorted(letters):
        body.append(f'<h2 class="sec" id="{L}">{L}</h2><ul class="list">')
        for t, k, s, short in letters[L]:
            body.append(f'<li><a href="../../{k}/{s}.html"><strong>{E(t)}</strong>'
                        f'<span>{E(SEC_TITLE[k])} · {E(short)}</span></a></li>')
        body.append("</ul>")
    body.append(cta_html)
    w("library/directory/a-z/index.html", "A–Z Index", "".join(body),
      "Every entry in the White Cloud library, alphabetically.", og="website")

    # ---------- 总入口 ----------
    order = ["biases", "concepts", "symptoms", "sleep", "exercises", "daily",
             "reframe", "path", "scenarios", "work", "relationships", "students", "parents", "caregivers", "freelancers", "faq", "therapy", "tools"]
    counts = {k: len(v) for k, v in DATA.items()}
    counts["daily"] = len(DAILY)
    if PATH:
        counts["path"] = 1
    else:
        counts.pop("path", None)
    cards = []
    for k in order:
        if not counts.get(k):
            continue
        href = f"{k}/index.html"
        n = counts[k]
        cards.append(f'<a href="{href}"><strong>{E(SEC_TITLE[k])}</strong>'
                     f'<span>{E(SEC_DESC[k])} · {n} pages</span></a>')
    cards.append('<a href="directory/a-z/index.html"><strong>A–Z Resource Index</strong>'
                 f'<span>Everything in one alphabetical list · {len(allent)} entries</span></a>')
    total = len(out) + 1
    body = ["<h1>The Library</h1>",
            f'<p class="meta">{total} pages</p>',
            "<p>Long-form articles are the front door. This is the back room: definitions, symptom names, "
            "practices, and cards you can come back to when a specific thought shows up again.</p>",
            '<div class="libgrid">' + "".join(cards) + "</div>",
            cta_html]
    w("library/index.html", "The Library", "".join(body),
      "Cognitive biases, psychology concepts, symptoms, practices and daily cards.", og="website")

    return out