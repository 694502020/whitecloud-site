#!/usr/bin/env python3
"""把整个项目推到 GitHub Pages。零依赖，只用标准库。

增量上传：先读远端 tree，算本地每个文件的 git blob sha，只上传有变化的文件，
其余直接复用远端 sha 组装新 tree。上千页面也能很快推完。

用法：
    set GITHUB_TOKEN=ghp_xxx
    python deploy.py                 # 默认仓库名 whitecloud-site
"""
import hashlib, json, os, sys, time, urllib.request, urllib.error

API = "https://api.github.com"
TOKEN = os.environ.get("GITHUB_TOKEN", "").strip()
REPO = sys.argv[1] if len(sys.argv) > 1 else "whitecloud-site"
BASE = os.path.dirname(os.path.abspath(__file__))
DOCS = os.path.join(BASE, "docs")
SKIP_DIRS = {".git", "__pycache__", ".vscode", ".idea", "node_modules"}


def call(method, path, payload=None, ok=(200, 201, 204, 304, 409, 422), timeout=90):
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
        with urllib.request.urlopen(req, timeout=timeout) as r:
            body = r.read().decode() or "{}"
            return r.status, (json.loads(body) if body.strip().startswith(("{", "[")) else body)
    except urllib.error.HTTPError as e:
        body = e.read().decode()
        if e.code not in ok:
            raise SystemExit(f"[{e.code}] {method} {path}\n{body[:800]}")
        try:
            return e.code, json.loads(body)
        except Exception:
            return e.code, body


def git_sha(data: bytes) -> str:
    h = hashlib.sha1()
    h.update(b"blob %d\0" % len(data))
    h.update(data)
    return h.hexdigest()


def local_files():
    """{仓库内路径: bytes}，整站镜像，外加 Pages / IndexNow 需要的隐藏文件。"""
    out = {}
    for root, dirs, names in os.walk(BASE):
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
        for n in names:
            if n.endswith((".log", ".err")):
                continue
            full = os.path.join(root, n)
            rel = os.path.relpath(full, BASE).replace("\\", "/")
            out[rel] = open(full, "rb").read()
    out["docs/.nojekyll"] = b""
    keyfile = os.path.join(BASE, "indexnow_key.txt")
    if os.path.exists(keyfile):
        key = open(keyfile, encoding="utf-8").read().strip()
        if key:
            out[f"docs/{key}.txt"] = key.encode()
    return out


def remote_tree(owner):
    st, ref = call("GET", f"/repos/{owner}/{REPO}/git/ref/heads/main", ok=(200, 404, 409))
    if not (isinstance(ref, dict) and "object" in ref):
        return {}, []
    sha = ref["object"]["sha"]
    st, t = call("GET", f"/repos/{owner}/{REPO}/git/trees/{sha}?recursive=1")
    blobs = {e["path"]: e["sha"] for e in t.get("tree", []) if e.get("type") == "blob"}
    return blobs, [sha]


def main():
    if not TOKEN:
        raise SystemExit("缺少 GITHUB_TOKEN 环境变量")
    st, me = call("GET", "/user")
    owner = me["login"]
    print(f"账号：{owner}")

    st, repo = call("GET", f"/repos/{owner}/{REPO}", ok=(200, 404))
    if st == 404:
        st, repo = call("POST", "/user/repos", {
            "name": REPO, "private": False, "auto_init": False, "description": "White Cloud 站点"})
        print(f"已创建仓库：{repo['html_url']}")
    else:
        print(f"仓库已存在：{repo['html_url']}")

    blobs, parents = remote_tree(owner)
    if not parents:
        import base64
        content = base64.b64encode(open(os.path.join(DOCS, "index.html"), "rb").read()).decode()
        call("PUT", f"/repos/{owner}/{REPO}/contents/index.html",
             {"message": "初始化站点", "content": content})
        blobs, parents = remote_tree(owner)
        print("空仓库，已建首个提交")

    files = local_files()
    shas, upload = {}, []
    for rel, data in files.items():
        s = git_sha(data)
        shas[rel] = s
        if blobs.get(rel) != s:
            upload.append((rel, data))

    removed = [p for p in blobs if p not in files]
    print(f"本地 {len(files)}｜改动 {len(upload)}｜删除 {len(removed)}｜未变 {len(files)-len(upload)}")

    for i, (rel, data) in enumerate(upload, 1):
        for attempt in range(3):
            try:
                st, b = call("POST", f"/repos/{owner}/{REPO}/git/blobs",
                             {"content": data.decode("utf-8"), "encoding": "utf-8"})
                shas[rel] = b["sha"]
                break
            except (SystemExit, urllib.error.URLError, TimeoutError):
                if attempt == 2:
                    raise
                time.sleep(2 + attempt * 3)
        if i % 100 == 0:
            print(f"  已上传 {i}/{len(upload)}")

    tree = [{"path": p, "mode": "100644", "type": "blob", "sha": shas[p]} for p, _ in upload]
    for p in removed:
        tree.append({"path": p, "mode": "100644", "type": "blob", "sha": None})
    payload = {"tree": tree}
    if parents and len(upload) + len(removed) < len(files):
        payload["base_tree"] = parents[0]
    t = {}
    for attempt in range(4):
        st, t = call("POST", f"/repos/{owner}/{REPO}/git/trees", payload)
        if isinstance(t, dict) and "sha" in t:
            break
        print(f"  tree 创建失败 [{st}] {str(t)[:400]}")
        time.sleep(3 + attempt * 4)
    if not (isinstance(t, dict) and "sha" in t):
        raise SystemExit("tree 创建连续失败，未提交")
    print(f"tree: {t['sha'][:8]}")

    st, c = call("POST", f"/repos/{owner}/{REPO}/git/commits",
                 {"message": f"更新站点（{len(upload)} 个文件变更）", "tree": t["sha"], "parents": parents})
    call("PATCH", f"/repos/{owner}/{REPO}/git/refs/heads/main", {"sha": c["sha"], "force": False})
    print(f"commit: {c['sha'][:8]}")

    st, p = call("GET", f"/repos/{owner}/{REPO}/pages", ok=(200, 404))
    if st == 404:
        st, p = call("POST", f"/repos/{owner}/{REPO}/pages", {"source": {"branch": "main", "path": "/docs"}})
        print("已开启 Pages")
    elif p.get("source", {}).get("path") != "/docs":
        call("PUT", f"/repos/{owner}/{REPO}/pages", {"source": {"branch": "main", "path": "/docs"}})
        print("已调整 Pages 到 /docs")
    else:
        call("POST", f"/repos/{owner}/{REPO}/pages/builds")
        print("Pages 已配置，触发重建")

    url = p.get("html_url") or f"https://{owner}.github.io/{REPO}/"
    for i in range(25):
        time.sleep(8)
        st, b = call("GET", f"/repos/{owner}/{REPO}/pages/builds/latest", ok=(200, 404, 409))
        status = b.get("status") if isinstance(b, dict) else "?"
        print(f"  构建中… {status}")
        if status == "built":
            print("构建完成 ✔")
            break
    print(url)


main()