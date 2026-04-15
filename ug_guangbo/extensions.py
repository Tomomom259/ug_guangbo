from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

from scrapy import signals


class CrawlStatsExtension:
    def __init__(self, output_path: str) -> None:
        self.output_path = Path(output_path)

    @classmethod
    def from_crawler(cls, crawler):
        extension = cls(crawler.settings.get("STATS_OUTPUT_PATH"))
        crawler.signals.connect(extension.spider_closed, signal=signals.spider_closed)
        return extension

    def spider_closed(self, spider, reason: str) -> None:
        stats = spider.crawler.stats.get_stats()
        raw_pages = int(stats.get("pages/raw_total", 0))
        article_pages = int(stats.get("pages/article_total", 0))
        exact_docs = int(stats.get("documents/exact_deduped", 0))
        near_docs = int(stats.get("documents/near_deduped", 0))

        exact_dedupe_rate = (article_pages - exact_docs) / article_pages if article_pages else 0.0
        near_dedupe_rate = (exact_docs - near_docs) / exact_docs if exact_docs else 0.0
        total_dedupe_rate = (article_pages - near_docs) / article_pages if article_pages else 0.0

        payload = {
            "generated_at": datetime.now(timezone.utc).replace(microsecond=0).isoformat(),
            "finish_reason": reason,
            "raw_page_count": raw_pages,
            "article_page_count": article_pages,
            "exact_deduped_document_count": exact_docs,
            "near_deduped_document_count": near_docs,
            "url_duplicate_count": int(stats.get("documents/dropped_duplicate_url", 0)),
            "exact_duplicate_count": int(stats.get("documents/dropped_duplicate_exact", 0)),
            "near_duplicate_count": int(stats.get("documents/dropped_duplicate_near", 0)),
            "article_filter_rate": round((raw_pages - article_pages) / raw_pages, 6) if raw_pages else 0.0,
            "exact_dedupe_rate": round(exact_dedupe_rate, 6),
            "near_dedupe_rate": round(near_dedupe_rate, 6),
            "total_dedupe_rate": round(total_dedupe_rate, 6),
        }

        self.output_path.parent.mkdir(parents=True, exist_ok=True)
        self.output_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
