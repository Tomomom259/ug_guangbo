from __future__ import annotations

import os


def getenv_bool(name: str, default: bool) -> bool:
    value = os.getenv(name)
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


def getenv_float(name: str, default: float) -> float:
    value = os.getenv(name)
    return float(value) if value is not None else default


def getenv_int(name: str, default: int) -> int:
    value = os.getenv(name)
    return int(value) if value is not None else default


BOT_NAME = "ug_guangbo"

SPIDER_MODULES = ["ug_guangbo.spiders"]
NEWSPIDER_MODULE = "ug_guangbo.spiders"

ROBOTSTXT_OBEY = getenv_bool("SCRAPY_ROBOTSTXT_OBEY", True)

USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/124.0 Safari/537.36 ug_guangbo/1.0"
)

CONCURRENT_REQUESTS = getenv_int("SCRAPY_CONCURRENT_REQUESTS", 1)
CONCURRENT_REQUESTS_PER_DOMAIN = getenv_int("SCRAPY_CONCURRENT_REQUESTS_PER_DOMAIN", 1)
DOWNLOAD_DELAY = getenv_float("SCRAPY_DOWNLOAD_DELAY", 2.5)
RANDOMIZE_DOWNLOAD_DELAY = True
DOWNLOAD_TIMEOUT = getenv_int("SCRAPY_DOWNLOAD_TIMEOUT", 30)

AUTOTHROTTLE_ENABLED = True
AUTOTHROTTLE_START_DELAY = getenv_float("SCRAPY_AUTOTHROTTLE_START_DELAY", 2.5)
AUTOTHROTTLE_MAX_DELAY = getenv_float("SCRAPY_AUTOTHROTTLE_MAX_DELAY", 15.0)
AUTOTHROTTLE_TARGET_CONCURRENCY = getenv_float("SCRAPY_AUTOTHROTTLE_TARGET_CONCURRENCY", 1.0)

RETRY_ENABLED = True
RETRY_TIMES = getenv_int("SCRAPY_RETRY_TIMES", 3)
RETRY_HTTP_CODES = [408, 429, 500, 502, 503, 504, 522, 524]

COOKIES_ENABLED = False
TELNETCONSOLE_ENABLED = False
LOG_LEVEL = os.getenv("SCRAPY_LOG_LEVEL", "INFO")
LOG_FILE = os.getenv("SCRAPY_LOG_FILE") or None

DEFAULT_REQUEST_HEADERS = {
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "ug,zh-CN;q=0.8,zh;q=0.7,en;q=0.5",
}

ITEM_PIPELINES = {
    "ug_guangbo.pipelines.JsonlCorpusPipeline": 300,
}

EXTENSIONS = {
    "ug_guangbo.extensions.CrawlStatsExtension": 500,
}

REQUEST_FINGERPRINTER_IMPLEMENTATION = "2.7"

SITE_RULES_PATH = os.getenv("SITE_RULES_PATH", "config/site_rules.json")
OUTPUT_JSONL_PATH = os.getenv("OUTPUT_JSONL_PATH", "output/ug_guangbo_corpus.jsonl")
STATE_DB_PATH = os.getenv("STATE_DB_PATH", "state/crawl_state.sqlite3")
STATS_OUTPUT_PATH = os.getenv("STATS_OUTPUT_PATH", "output/ug_guangbo_stats.json")
JOBDIR = os.getenv("SCRAPY_JOBDIR", "state/job")
