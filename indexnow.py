#!/usr/bin/env python3
"""IndexNow 主动提交：把 sitemap 里的所有 URL 推给 Bing / Yandex / Seznam。
不需要任何账号登录，只要网站根目录放着 <key>.txt。

用法：python indexnow.py
"""
import json, os, re, urllib.request, urllib.error

BASE = os.path.dirname(os.path.abspath(__file__))
KEY = open(os.path.join(BASE, "indexnow_key.txt"), encoding="utf-8").read().strip()
HOST = "694502020.github.io"
PREFIX = "/whitecloud-site"
KEY_URL = f"https://{HOST}{PREFIX}/{KEY}.txt"

ENDPOINTS = [
    "https://api.indexnow.org/indexnow",
    "https://www.bing.com/indexnow",
    "https://yandex.com/indexnow",
]


def urls():
    xml = open(os.path.join(BASE, "docs", "sitemap.xml"), encoding="utf-8").read()
    return re.findall(r"<loc>([^<]+)</loc>", xml)


def post(ep, payload):
    req = urllib.request.Request(ep, data=json.dumps(payload).encode(), method="POST")
    req.add_header("Content-Type", "application/json; charset=utf-8")
    req.add_header("User-Agent", "whitecloud-indexnow")
    try:
        with urllib.request.urlopen(req, timeout=45) as r:
            return r.status, r.read().decode()[:200]
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode()[:300]
    except Exception as e:
        return "ERR", str(e)[:200]


def main():
    u = urls()
    print(f"待提交 {len(u)} 个 URL，key = {KEY}")
    payload = {"host": HOST, "key": KEY, "keyLocation": KEY_URL, "urlList": u}
    for ep in ENDPOINTS:
        code, body = post(ep, payload)
        print(f"{ep} -> {code} {body}")


main()
