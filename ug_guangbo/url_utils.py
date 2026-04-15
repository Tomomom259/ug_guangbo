from __future__ import annotations

import re
from urllib.parse import urljoin, urlparse, urlunparse

from w3lib.url import canonicalize_url

from ug_guangbo.site_config import SiteRules

ASSET_EXTENSIONS = frozenset(
    {
        ".jpg",
        ".jpeg",
        ".png",
        ".gif",
        ".bmp",
        ".webp",
        ".svg",
        ".ico",
        ".mp4",
        ".avi",
        ".mov",
        ".mp3",
        ".wav",
        ".zip",
        ".rar",
        ".7z",
        ".pdf",
        ".doc",
        ".docx",
        ".xls",
        ".xlsx",
        ".ppt",
        ".pptx",
        ".css",
        ".js",
        ".json",
        ".xml",
    }
)

SCRIPT_URL_PATTERNS = (
    re.compile(r"""(?P<quote>['"])(?P<url>https?://[^"'\\\s<>]+)(?P=quote)""", re.IGNORECASE),
    re.compile(r"""(?P<quote>['"])(?P<url>//[^"'\\\s<>]+)(?P=quote)""", re.IGNORECASE),
    re.compile(r"""(?P<quote>['"])(?P<url>/(?!/)[^"'\\\s<>]+)(?P=quote)""", re.IGNORECASE),
    re.compile(r"""(?P<quote>['"])(?P<url>(?:\./|\.\./)[^"'\\\s<>]+)(?P=quote)""", re.IGNORECASE),
)

SCRIPT_PAGE_EXTENSIONS = (".html", ".htm", ".shtml", ".php", ".asp", ".aspx")


def normalize_url(url: str, force_https: bool = False, strip_query: bool = True) -> str:
    canonical = canonicalize_url(url, keep_fragments=False)
    parsed = urlparse(canonical)
    scheme = "https" if force_https and parsed.scheme in {"http", "https"} else parsed.scheme
    netloc = parsed.netloc.lower()
    path = parsed.path or "/"
    query = "" if strip_query else parsed.query
    return urlunparse((scheme, netloc, path, "", query, ""))


def is_allowed_domain(url: str, allowed_domains: tuple[str, ...] | list[str]) -> bool:
    hostname = (urlparse(url).hostname or "").lower()
    for domain in allowed_domains:
        normalized = domain.lower()
        if hostname == normalized or hostname.endswith(f".{normalized}"):
            return True
    return False


def has_binary_extension(url: str) -> bool:
    path = (urlparse(url).path or "").lower()
    return any(path.endswith(extension) for extension in ASSET_EXTENSIONS)


def _normalize_script_text(script_text: str) -> str:
    return script_text.replace("\\/", "/").replace("\\u002f", "/").replace("\\u002F", "/")


def _looks_like_page_url(candidate: str) -> bool:
    parsed = urlparse(urljoin("https://placeholder.invalid/", candidate))
    path = (parsed.path or "").lower()
    if not path or path == "/":
        return False
    return path.endswith(SCRIPT_PAGE_EXTENSIONS) or path.endswith("/")


def should_skip_crawl(url: str, site_rules: SiteRules) -> bool:
    normalized = url.lower()
    if not is_allowed_domain(url, site_rules.allowed_domains):
        return True
    if has_binary_extension(url):
        return True
    return any(pattern.search(normalized) for pattern in site_rules.compiled_skip_crawl_url_patterns)


def build_follow_url(base_url: str, href: str | None, site_rules: SiteRules) -> str | None:
    if not href:
        return None

    href = href.strip()
    if not href or href.startswith(("javascript:", "mailto:", "tel:", "#")):
        return None

    absolute_url = urljoin(base_url, href)
    parsed = urlparse(absolute_url)
    if parsed.scheme not in {"http", "https"}:
        return None

    normalized = normalize_url(absolute_url)
    if should_skip_crawl(normalized, site_rules):
        return None
    return normalized


def build_script_asset_url(
    base_url: str,
    src: str | None,
    allowed_domains: tuple[str, ...] | list[str],
) -> str | None:
    return None


def extract_follow_urls_from_scripts(
    base_url: str,
    script_texts: list[str] | tuple[str, ...],
    site_rules: SiteRules,
) -> set[str]:
    next_urls: set[str] = set()
    for script_text in script_texts:
        if not script_text:
            continue
        normalized_script = _normalize_script_text(script_text)
        for pattern in SCRIPT_URL_PATTERNS:
            for match in pattern.finditer(normalized_script):
                candidate = match.group("url").strip()
                if not _looks_like_page_url(candidate):
                    continue
                next_url = build_follow_url(base_url, candidate, site_rules)
                if next_url:
                    next_urls.add(next_url)
    return next_urls
