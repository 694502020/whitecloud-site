#!/usr/bin/env python3
"""把 docs/ 一键推到 GitHub Pages。零依赖，只用标准库。

用法：
    set GITHUB_TOKEN=ghp_xxx
    python deploy.py                 # 默认仓库名 whitecloud-site
    python deploy.py my-repo-name    # 自定义仓库名

做的事：
 1. 校验 token，拿到你的用户名
 2. 创建仓库（已存在就复用）
 3. 用 Git Data API 一次性提交整棵 docs/ 目录（单次 commit，不是几十次提交）
 4. 开启 Pages，Source = main 分支 /docs
 5. 轮询 Pages 构建状态，打印最终网址
"""
import base64, json, os, sys, time, urllib.request, urllib.error

API = "https://api.github.com"
TOKEN = os.environ.get("GITHUB_TOKEN", "").strip()
REPO = sys.argv[1] if len(sys.argv) > 1 else "whitecloud-site"
DOCS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "docs")


def call(method, path, payload=None, ok=(200, 201, 204, 304, 409, 422)):
    url = API + path
    data = json.dumps(payload).encode() if payload is not None else None
    req = urllib.request.Request(url, data=data, method=method)
    req.add_header("Authorization", "Bearer " + TOKEN)
    req.add_header("Accept", "application/vnd.github+json")
    req.add_header("X-GitHub-Api-Version", "2022-11-28")
    req.add_header("User-Agent", "whitecloud-deploy")
    if data:
        req.add_header("Content-Type", "application/json")
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            body = r.read().decode() or "{}"
            return r.status, (json.loads(body) if body.strip().startswith(("{", "[")) else body)
    except urllib.error.HTTPError as e:
        body = e.read().decode()
        if e.code not in ok:
            raise SystemExit(f"[{e.code}] {method} {path}\n{body}")
        try:
            return e.code, json.loads(body)
        except Exception:
            return e.code, body


def collect():
    """整个项目目录一起推：content/ 源码 + docs/ 成品，仓库自包含。"""
    base = os.path.dirname(os.path.abspath(__file__))
    files = []
    for root, dirs, names in os.walk(base):
        dirs[:] = [d for d in dirs if d not in (".git", "__pycache__")]
        for n in names:
            full = os.path.join(root, n)
            rel = os.path.relpath(full, base).replace("\\", "/")
            files.append((rel, full))
    return sorted(files)


def main():
    if not TOKEN:
        raise SystemExit("缺少 GITHUB_TOKEN 环境变量")
    st, me = call("GET", "/user")
    owner = me["login"]
    print(f"账号：{owner}")

    st, repo = call("GET", f"/repos/{owner}/{REPO}", ok=(200, 404))
    if st == 404:
        st, repo = call("POST", "/user/repos", {
            "name": REPO, "private": False, "auto_init": False,
            "description": "White Cloud 站点",
        })
        print(f"已创建仓库：{repo['html_url']}")
    else:
        print(f"仓库已存在：{repo['html_url']}")

    # 空仓库调不了 Git Data API（409 Git Repository is empty），先用 Contents API 建第一个提交
    st, ref = call("GET", f"/repos/{owner}/{REPO}/git/ref/heads/main", ok=(200, 404, 409))
    if not (isinstance(ref, dict) and "object" in ref):
        content = base64.b64encode(
            open(os.path.join(DOCS, "index.html"), "rb").read()).decode()
        call("PUT", f"/repos/{owner}/{REPO}/contents/index.html",
             {"message": "初始化站点", "content": content})
        print("空仓库，已用 index.html 建首个提交")

    files = collect()
    print(f"待上传 {len(files)} 个文件")

    blobs = {}
    for rel, full in files:
        content = open(full, "rb").read().decode("utf-8")
        st, b = call("POST", f"/repos/{owner}/{REPO}/git/blobs",
                     {"content": content, "encoding": "utf-8"})
        blobs[rel] = b["sha"]
    blobs["docs/.nojekyll"] = call("POST", f"/repos/{owner}/{REPO}/git/blobs",
                                   {"content": "", "encoding": "utf-8"})[1]["sha"]
    # IndexNow 密钥文件（Bing / Yandex 免登录验证用），build.py 会清空 docs，所以在这里补
    keyfile = os.path.join(os.path.dirname(os.path.abspath(__file__)), "indexnow_key.txt")
    if os.path.exists(keyfile):
        key = open(keyfile, encoding="utf-8").read().strip()
        blobs[f"docs/{key}.txt"] = call("POST", f"/repos/{owner}/{REPO}/git/blobs",
                                        {"content": key, "encoding": "utf-8"})[1]["sha"]

    tree = [{"path": p, "mode": "100644", "type": "blob", "sha": s} for p, s in blobs.items()]
    st, t = call("POST", f"/repos/{owner}/{REPO}/git/trees", {"tree": tree})
    print(f"tree: {t['sha'][:8]}")

    # 如果有历史提交，接在最新提交之后
    st, ref = call("GET", f"/repos/{owner}/{REPO}/git/ref/heads/main", ok=(200, 404, 409))
    parents = [ref["object"]["sha"]] if isinstance(ref, dict) and "object" in ref else []
    st, c = call("POST", f"/repos/{owner}/{REPO}/git/commits",
                 {"message": "更新站点", "tree": t["sha"], "parents": parents})
    if parents:
        call("PATCH", f"/repos/{owner}/{REPO}/git/refs/heads/main", {"sha": c["sha"], "force": False})
    else:
        call("POST", f"/repos/{owner}/{REPO}/git/refs", {"ref": "refs/heads/main", "sha": c["sha"]})
    print(f"commit: {c['sha'][:8]}")

    st, p = call("GET", f"/repos/{owner}/{REPO}/pages", ok=(200, 404))
    if st == 404:
        st, p = call("POST", f"/repos/{owner}/{REPO}/pages",
                     {"source": {"branch": "main", "path": "/docs"}})
        print("已开启 Pages")
    elif p.get("source", {}).get("path") != "/docs":
        call("PUT", f"/repos/{owner}/{REPO}/pages",
             {"source": {"branch": "main", "path": "/docs"}})
        print("已调整 Pages 到 /docs")
    else:
        call("POST", f"/repos/{owner}/{REPO}/pages/builds")
        print("Pages 已配置，触发重建")

    url = p.get("html_url") or f"https://{owner}.github.io/{REPO}/"
    print(f"站点地址：{url}")
    for i in range(20):
        time.sleep(8)
        st, b = call("GET", f"/repos/{owner}/{REPO}/pages/builds/latest", ok=(200, 404, 409))
        status = b.get("status") if isinstance(b, dict) else "?"
        print(f"  构建中… {status}")
        if status == "built":
            print("构建完成 ✔")
            break
    print(url)


main()
