# ug_guangbo

基于 Scrapy 的 `uycnr.com` 维吾尔语新闻爬虫项目，按 `ug_tianshan` 的同样标准实现站内递归发现、正文抽取、URL 去重、正文精确去重和近重复去重，输出适合大模型预训练的 `jsonl` 语料。

## 站点特性

- 站点限定在 `uycnr.com`
- 保留 `http`，不强制升级到 `https`
- 文章页模式：`/<channel>/YYYYMM/tYYYYMMDD_<id>.html`
- 栏目页通过内联 `pageHtml(...)` 脚本生成历史分页，爬虫会自动展开 `index_1.html`、`index_2.html` 等归档页
- 文章正文主要从 `div.articleMain` / `div.TRS_Editor` 抽取

## 默认输出

- 语料文件：`output/ug_guangbo_corpus.jsonl`
- 统计文件：`output/ug_guangbo_stats.json`
- 预览文件：`output/ug_guangbo_corpus.preview.txt`
- 去重状态库：`state/crawl_state.sqlite3`
- 断点续爬目录：`state/job`

## 运行

```powershell
cd D:\pythonProject\ug_guangbo
.\.venv\Scripts\python run_spider.py
```

直接使用 Scrapy：

```powershell
.\.venv\Scripts\python -m scrapy crawl guangbo_uyghur
```

预览输出：

```powershell
.\.venv\Scripts\python preview_jsonl.py --limit 20
```

测试：

```powershell
cd D:\pythonProject\ug_guangbo
.\.venv\Scripts\python -m unittest discover -s tests -v
```
