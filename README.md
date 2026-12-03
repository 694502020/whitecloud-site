# White Cloud 个人主页

1. 改 `build.py` 顶部的 `AMAZON_URL` / `FIVERR_URL`（以及简介文字）
2. 新增文章：往 `content/` 放 `31_标题.txt`（第一行标题，空行分段）；英文版放 `content_en/31_en.txt`（编号对应）。然后 `python build.py`
3. 推到 GitHub，仓库 Settings → Pages → Source 选 `main` 分支的 `/docs` 目录
4. 改 `build.py` 里的 `SITE_URL`（发布后的真实网址，末尾不加 /），重新 `python build.py`
5. 去 Google Search Console / Bing Webmaster 添加网站，提交 `sitemap.xml`
