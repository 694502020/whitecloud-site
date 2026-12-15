# White Cloud（抗焦虑与独立旅行指南）

站点首页：https://694502020.github.io/whitecloud-site/
中文版：https://694502020.github.io/whitecloud-site/zh/index.html
文章索引：https://694502020.github.io/whitecloud-site/articles.html

英文为主站，中文在 /zh/。

1. 改 `build.py` 顶部的 `AMAZON_URL` / `FIVERR_URL`
2. 英文文章：`content_en/NN_en.txt`（第一行标题，空行分段）；中文补充：`content/NN_标题.txt`；编号对应
3. `python build.py`（会先清空再重新生成 `docs/`）
4. 推到 GitHub：先删掉仓库里旧的 `docs/` 再放新的，Settings → Pages 选 `main` 的 `/docs`
5. Google Search Console / Bing Webmaster 提交 `sitemap.xml`
