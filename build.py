#!/usr/bin/env python3
"""零依赖静态站生成器：content/*.txt -> docs/*.html
用法：python build.py   （GitHub Pages 选择 main 分支的 /docs 目录发布）"""
import glob, html, json, os, re, datetime, shutil

# ====== 只改这里 ======
SITE_NAME = "White Cloud"
TAGLINE = "换个角度，松开过度思考"
SITE_URL = "https://694502020.github.io/whitecloud-site"  # 发布后的网址，末尾不要加 /
AMAZON_URL = "https://www.amazon.com/dp/B0GX2YHCMQ"      # 电子书详情页
FIVERR_URL = "https://www.fiverr.com/s/P4m0Ylw"          # Fiverr Gig 短链
BOOK_TITLE = "How to Eliminate Anxiety at its Root and Achieve Ultimate Peace of Mind"
ABOUT = ("我是 White Cloud。我写关于焦虑、过度思考和自我苛责的文字，核心只有一个想法："
         "很多痛苦不是事情本身带来的，而是我们看待它的方式。换个视角，把现实当成一次临时的体验，"
         "人会松很多。")
DISCLAIMER = "本站内容为个人思考与经验分享，不构成医疗或心理治疗建议。如果困扰严重影响生活，请寻求专业人士帮助。"
# ======================

E = html.escape
EXT = 'target="_blank" rel="noopener noreferrer"'

TXT = {
 "zh": dict(lang="zh-CN", tag=TAGLINE, about=ABOUT, disc=DISCLAIMER, nav=("文章","电子书","一对一"), other="English", home="White Cloud · 缓解焦虑、停止过度思考的心理笔记",
   all="全部文章", latest="最新文章", read="开始读文章", more="查看全部 {n} 篇 →",
   cta="如果这篇刚好说到你：我在一本英文电子书里，把这套“视角转换”讲得更完整；也可以直接和我聊聊。",
   b1="读电子书 ↗", b2="一对一聊聊 ↗", book="电子书", coach="一对一视角转换咨询",
   bookp="从根源缓解焦虑、停止过度思考、松开限制性信念。核心思路：不再陷入“不断修复不安全感”的循环，把现实当成一次临时的 VR 体验，从另一个角度获得平静。（英文）",
   coachp="帮你梳理思绪里的死结，换个角度看问题，松开过度思考。这是情绪疏导与视角转换，不是医疗或心理治疗。（Fiverr，英文）",
   v1="在 Amazon 查看 ↗", v2="在 Fiverr 查看 ↗"),
 "en": dict(lang="en", tag="Shift your perspective, loosen overthinking",
   about="I'm White Cloud. I write about anxiety, overthinking and harsh self-criticism, built around one idea: much of our suffering comes not from events themselves but from how we see them. Shift your perspective, treat reality as a temporary experience, and things loosen up.",
   disc="Content on this site is personal reflection and shared experience. It is not medical or psychological treatment advice. If distress seriously affects your life, please seek professional help.",
   nav=("Articles","Ebook","1-on-1"), other="中文", home="White Cloud · Ease Anxiety & Stop Overthinking", all="All articles", latest="Latest articles", read="Start reading",
   more="See all {n} articles →",
   cta="If this one hit home: my ebook goes much deeper into this shift in perspective, or you can talk it through with me one-on-one.",
   b1="Read the ebook ↗", b2="Talk 1-on-1 ↗", book="Ebook", coach="1-on-1 Perspective-Shift Coaching",
   bookp="Ease anxiety at its root, stop overthinking, and release limiting beliefs. The core idea: stop the exhausting loop of fixing your insecurity, and treat reality as a temporary VR experience to find peace from a different angle.",
   coachp="I'll help you untangle the knots in your thinking, see the problem from a new angle, and loosen the grip of overthinking. This is emotional support and perspective-shifting, not medical or psychological treatment.",
   v1="View on Amazon ↗", v2="View on Fiverr ↗"),
}

def load(lang):
    arts = []
    pat = "content/*.txt" if lang == "zh" else "content_en/*.txt"
    for p in sorted(glob.glob(pat)):
        n = int(os.path.basename(p).split("_")[0])
        lines = [l.strip() for l in open(p, encoding="utf-8").read().splitlines()]
        paras = [l for l in lines[1:] if l]
        lim = 60 if lang == "zh" else 120
        ex = paras[0] if len(paras[0]) <= lim else paras[0][:lim].rsplit(" ", 1)[0] if lang == "en" else paras[0][:lim]
        if ex != paras[0]: ex += "…"
        arts.append(dict(n=n, title=lines[0], paras=paras, file=f"article-{n:02d}.html", excerpt=ex))
    return arts

def page(lang, title, body, other_href, desc="", path="", alt=None, ld=None):
    t = TXT[lang]; up = "" if lang == "en" else "../"
    full = f"{title} · {SITE_NAME}" if title else t["home"]
    desc = desc or t["about"]
    url = f"{SITE_URL}/{path}"
    n = t["nav"]
    seo = f'<link rel="canonical" href="{url}">'
    if alt:
        zh_p, en_p = (path, alt) if lang == "zh" else (alt, path)
        seo += (f'<link rel="alternate" hreflang="zh-CN" href="{SITE_URL}/{zh_p}">'
                f'<link rel="alternate" hreflang="en" href="{SITE_URL}/{en_p}">'
                f'<link rel="alternate" hreflang="x-default" href="{SITE_URL}/{en_p}">')
    seo += (f'<meta property="og:type" content="{"article" if title else "website"}">'
            f'<meta property="og:title" content="{E(full)}"><meta property="og:description" content="{E(desc)}">'
            f'<meta property="og:url" content="{url}"><meta property="og:site_name" content="{E(SITE_NAME)}">'
            f'<meta property="og:locale" content="{"zh_CN" if lang == "zh" else "en_US"}">'
            f'<meta name="twitter:card" content="summary">')
    if ld:
        seo += '<script type="application/ld+json">' + json.dumps(ld, ensure_ascii=False) + "</script>"
    return f"""<!doctype html>
<html lang="{t['lang']}"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{E(full)}</title><meta name="description" content="{E(desc)}">
{seo}
<link rel="stylesheet" href="{up}style.css"></head><body>
<header class="top"><a class="brand" href="index.html">{E(SITE_NAME)}</a>
<nav><a href="articles.html">{n[0]}</a><a href="index.html#book">{n[1]}</a><a href="index.html#coaching">{n[2]}</a><a class="lang" href="{other_href}">{t['other']}</a></nav></header>
<main>{body}</main>
<footer><p>{E(t['disc'])}</p><p>© {E(SITE_NAME)}</p></footer></body></html>"""

def cta(t):
    return f"""<aside class="cta"><p>{E(t['cta'])}</p>
<p class="btns"><a class="btn" href="{AMAZON_URL}" {EXT}>{t['b1']}</a>
<a class="btn ghost" href="{FIVERR_URL}" {EXT}>{t['b2']}</a></p></aside>"""

def cards(t):
    return f"""<section id="book" class="card"><h2>{t['book']}</h2><h3>{E(BOOK_TITLE)}</h3>
<p>{E(t['bookp'])}</p><a class="btn" href="{AMAZON_URL}" {EXT}>{t['v1']}</a></section>
<section id="coaching" class="card"><h2>{t['coach']}</h2><p>{E(t['coachp'])}</p>
<a class="btn" href="{FIVERR_URL}" {EXT}>{t['v2']}</a></section>"""

def li(a):
    return f'<li><a href="{a["file"]}"><strong>{E(a["title"])}</strong><span>{E(a["excerpt"])}</span></a></li>'

def build():
    A = {l: load(l) for l in TXT}
    U = []
    shutil.rmtree("docs", ignore_errors=True); os.makedirs("docs/zh", exist_ok=True)
    css = open("style.css", encoding="utf-8").read()
    open("docs/style.css", "w", encoding="utf-8").write(css)
    for lang, arts in A.items():
        t = TXT[lang]; d = "docs" if lang == "en" else "docs/zh"
        o_idx = "../index.html" if lang == "zh" else "zh/index.html"
        o_pre = "../" if lang == "zh" else "zh/"
        other_has = {a["n"] for a in A["en" if lang == "zh" else "zh"]}
        w = lambda name, s: open(f"{d}/{name}", "w", encoding="utf-8").write(s)
        pf = "" if lang == "en" else "zh/"; of = "zh/" if lang == "en" else ""
        today = datetime.date.today().isoformat()
        more_lib = "library/index.html" if lang == "en" else "../library/index.html"
        more_txt = "More →" if lang == "en" else "更多 →"
        def reg(name, has_alt=True):
            U.append((pf + name, (of + name) if has_alt else None, lang, today))
        w("index.html", page(lang, "", f"""<section class="hero"><h1>{E(t['tag'])}</h1><p>{E(t['about'])}</p>
<a class="btn" href="articles.html">{t['read']}</a></section>
<h2 class="sec">{t['latest']}</h2><ul class="list">{''.join(li(a) for a in arts[:6])}</ul>
<p><a href="articles.html">{t['more'].format(n=len(arts))}</a></p>
<p><a class="btn ghost" href="{more_lib}">{more_txt}</a></p>{cards(t)}""", o_idx, t["about"], pf + "index.html", of + "index.html",
 {"@context": "https://schema.org", "@type": "WebSite", "name": SITE_NAME, "url": SITE_URL, "inLanguage": t["lang"],
  "description": t["about"], "author": {"@type": "Person", "name": SITE_NAME}}))
        reg("index.html")
        w("articles.html", page(lang, t["all"], f'<h1>{t["all"]}</h1><ul class="list">{"".join(li(a) for a in arts)}</ul>', o_pre + "articles.html", t["all"] + " · " + t["tag"], pf + "articles.html", of + "articles.html"))
        reg("articles.html")
        for i, a in enumerate(arts):
            prev = f'<a href="{arts[i-1]["file"]}">← {E(arts[i-1]["title"])}</a>' if i else "<span></span>"
            nxt = f'<a href="{arts[i+1]["file"]}">{E(arts[i+1]["title"])} →</a>' if i < len(arts)-1 else "<span></span>"
            body = "".join(f"<p>{E(p)}</p>" for p in a["paras"])
            oh = o_pre + a["file"] if a["n"] in other_has else o_idx
            w(a["file"], page(lang, a["title"], f'<article><h1>{E(a["title"])}</h1>{body}</article>{cta(t)}<nav class="pn">{prev}{nxt}</nav>', oh, a["excerpt"], pf + a["file"], (of + a["file"]) if a["n"] in other_has else None,
                {"@context": "https://schema.org", "@type": "Article", "headline": a["title"], "inLanguage": t["lang"],
                 "description": a["excerpt"], "author": {"@type": "Person", "name": SITE_NAME},
                 "mainEntityOfPage": f"{SITE_URL}/{pf}{a['file']}"}))
            reg(a["file"], a["n"] in other_has)
        print(lang, len(arts), "篇")

    # 知识库：libdata/*.txt -> docs/library/**
    if os.path.isdir("libdata"):
        import library
        lib = library.build_all("docs", SITE_URL, SITE_NAME, TXT["en"]["disc"], cta(TXT["en"]), today)
        for p in lib:
            U.append((p, None, "en", today))
        print("library", len(lib), "页")

    rows = []
    for p, alt, lang, d in U:
        links = ""
        if alt:
            zh_p, en_p = (p, alt) if lang == "zh" else (alt, p)
            links = (f'<xhtml:link rel="alternate" hreflang="zh-CN" href="{SITE_URL}/{zh_p}"/>'
                     f'<xhtml:link rel="alternate" hreflang="en" href="{SITE_URL}/{en_p}"/>')
        rows.append(f"<url><loc>{SITE_URL}/{p}</loc><lastmod>{d}</lastmod>{links}</url>")
    open("docs/sitemap.xml", "w", encoding="utf-8").write(
        '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" '
        'xmlns:xhtml="http://www.w3.org/1999/xhtml">\n' + "\n".join(rows) + "\n</urlset>\n")
    open("docs/robots.txt", "w", encoding="utf-8").write(f"User-agent: *\nAllow: /\nSitemap: {SITE_URL}/sitemap.xml\n")


if __name__ == "__main__":
    build()
