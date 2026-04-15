from __future__ import annotations

import re
from urllib.parse import urljoin

from ug_guangbo.url_utils import normalize_url

CHANNEL_PAGE_CALL_RE = re.compile(
    r'pageHtml\(\s*(?P<count>\d+)\s*,\s*(?P<current_index>\d+)\s*,\s*"(?P<page_name>[^"]+)"\s*,\s*"(?P<ext_name>[^"]+)"\s*\)',
    re.IGNORECASE,
)


def build_channel_archive_urls(
    page_url: str,
    page_name: str,
    ext_name: str,
    page_count: int,
) -> set[str]:
    if not page_url or not page_name or not ext_name or page_count <= 1:
        return set()

    channel_base_url = urljoin(page_url, "./")
    urls: set[str] = set()
    for page_index in range(1, page_count):
        archive_url = urljoin(channel_base_url, f"{page_name}_{page_index}.{ext_name}")
        urls.add(normalize_url(archive_url))
    return urls


def extract_pagination_urls(
    page_url: str,
    script_texts: list[str] | tuple[str, ...],
) -> set[str]:
    next_urls: set[str] = set()
    for script_text in script_texts:
        if not script_text:
            continue
        for match in CHANNEL_PAGE_CALL_RE.finditer(script_text):
            next_urls.update(
                build_channel_archive_urls(
                    page_url=page_url,
                    page_name=match.group("page_name").strip(),
                    ext_name=match.group("ext_name").strip(),
                    page_count=int(match.group("count")),
                )
            )
    return next_urls
