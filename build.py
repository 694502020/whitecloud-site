#!/usr/bin/env python3
"""零依赖静态站生成器：content/*.txt -> docs/*.html
用法：python build.py   （GitHub Pages 选择 main 分支的 /docs 目录发布）"""
import glob, html, os, re

# ====== 只改这里 ======
SITE_NAME = "White Cloud"
TAGLINE = "换个角度，松开过度思考"
AMAZON_URL = "https://www.amazon.com/"      # TODO: 换成你的电子书链接
FIVERR_URL = "https://www.fiverr.com/"      # TODO: 换成你的 Gig 链接
BOOK_TITLE = "How to Eliminate Anxiety at its Root and Achieve Ultimate Peace of Mind"
ABOUT = ("我是 White Cloud。我写关于焦虑、过度思考和自我苛责的文字，核心只有一个想法："
         "很多痛苦不是事情本身带来的，而是我们看待它的方式。换个视角，把现实当成一次临时的体验，"
         "人会松很多。")
DISCLAIMER = "本站内容为个人思考与经验分享，不构成医疗或心理治疗建议。如果困扰严重影响生活，请寻求专业人士帮助。"
# ======================

E = html.escape
EXT = 'target="_blank" rel="noopener noreferrer"'

def load():
    arts = []
    for p in sorted(glob.glob("content/*.txt")):
        n = int(os.path.basename(p).split("_")[0])
        lines = [l.strip() for l in open(p, encoding="utf-8").read().splitlines()]
        title = lines[0].rstrip("？?") + ("？" if lines[0].endswith(("？", "?")) else "")
        paras = [l for l in lines[1:] if l]
        arts.append(dict(n=n, title=title, paras=paras, file=f"article-{n:02d}.html",
                         excerpt=paras[0][:60] + ("…" if len(paras[0]) > 60 else "")))
    return arts

def page(title, body, desc=""):
    t = f"{title} · {SITE_NAME}" if title else f"{SITE_NAME} · {TAGLINE}"
    return f"""<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{E(t)}</title><meta name="description" content="{E(desc or TAGLINE)}">
<link rel="stylesheet" href="style.css"></head><body>
<header class="top"><a class="brand" href="index.html">{E(SITE_NAME)}</a>
<nav><a href="articles.html">文章</a><a href="index.html#book">电子书</a><a href="index.html#coaching">一对一</a></nav></header>
<main>{body}</main>
<footer><p>{E(DISCLAIMER)}</p><p>© {E(SITE_NAME)}</p></footer></body></html>"""

def cta():
    return f"""<aside class="cta"><p>如果这篇刚好说到你：我在一本英文电子书里，把这套“视角转换”讲得更完整；也可以直接和我聊聊。</p>
<p class="btns"><a class="btn" href="{AMAZON_URL}" {EXT}>读电子书 ↗</a>
<a class="btn ghost" href="{FIVERR_URL}" {EXT}>一对一聊聊 ↗</a></p></aside>"""

def cards():
    return f"""<section id="book" class="card"><h2>电子书</h2><h3>{E(BOOK_TITLE)}</h3>
<p>从根源缓解焦虑、停止过度思考、松开限制性信念。核心思路：不再陷入“不断修复不安全感”的循环，
把现实当成一次临时的 VR 体验，从另一个角度获得平静。（英文）</p>
<a class="btn" href="{AMAZON_URL}" {EXT}>在 Amazon 查看 ↗</a></section>
<section id="coaching" class="card"><h2>一对一视角转换咨询</h2>
<p>帮你梳理思绪里的死结，换个角度看问题，松开过度思考。这是情绪疏导与视角转换，不是医疗或心理治疗。（Fiverr，英文）</p>
<a class="btn" href="{FIVERR_URL}" {EXT}>在 Fiverr 查看 ↗</a></section>"""

def li(a):
    return f'<li><a href="{a["file"]}"><strong>{E(a["title"])}</strong><span>{E(a["excerpt"])}</span></a></li>'

def build():
    arts = load()
    os.makedirs("docs", exist_ok=True)
    w = lambda name, s: open(f"docs/{name}", "w", encoding="utf-8").write(s)
    w("style.css", open("style.css", encoding="utf-8").read())
    w("index.html", page("", f"""<section class="hero"><h1>{E(TAGLINE)}</h1><p>{E(ABOUT)}</p>
<a class="btn" href="articles.html">开始读文章</a></section>
<h2 class="sec">最新文章</h2><ul class="list">{''.join(li(a) for a in arts[:6])}</ul>
<p><a href="articles.html">查看全部 {len(arts)} 篇 →</a></p>{cards()}"""))
    w("articles.html", page("全部文章", f'<h1>全部文章</h1><ul class="list">{"".join(li(a) for a in arts)}</ul>'))
    for i, a in enumerate(arts):
        prev = f'<a href="{arts[i-1]["file"]}">← {E(arts[i-1]["title"])}</a>' if i else "<span></span>"
        nxt = f'<a href="{arts[i+1]["file"]}">{E(arts[i+1]["title"])} →</a>' if i < len(arts)-1 else "<span></span>"
        body = "".join(f"<p>{E(p)}</p>" for p in a["paras"])
        w(a["file"], page(a["title"], f'<article><h1>{E(a["title"])}</h1>{body}</article>{cta()}<nav class="pn">{prev}{nxt}</nav>', a["excerpt"]))
    print(f"生成 {len(arts)} 篇文章 + 首页 + 列表页 -> docs/")

build()
