from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from functools import cached_property
from pathlib import Path
from typing import Any


@dataclass
class ExtractionRules:
    article_meta_values: tuple[str, ...] = ("1",)
    title_selectors: tuple[str, ...] = ()
    publish_time_selectors: tuple[str, ...] = ()
    content_selectors: tuple[str, ...] = ()
    paragraph_selectors: tuple[str, ...] = ("p", "li", "blockquote")
    remove_selectors: tuple[str, ...] = ()

    @classmethod
    def from_dict(cls, data: dict[str, Any] | None) -> "ExtractionRules":
        payload = data or {}
        return cls(
            article_meta_values=tuple(payload.get("article_meta_values", ("1",))),
            title_selectors=tuple(payload.get("title_selectors", ())),
            publish_time_selectors=tuple(payload.get("publish_time_selectors", ())),
            content_selectors=tuple(payload.get("content_selectors", ())),
            paragraph_selectors=tuple(payload.get("paragraph_selectors", ("p", "li", "blockquote"))),
            remove_selectors=tuple(payload.get("remove_selectors", ())),
        )


@dataclass
class SiteRules:
    seed_urls: tuple[str, ...]
    allowed_domains: tuple[str, ...]
    force_response_encoding: str | None = "utf-8"
    min_uyghur_letters: int = 30
    near_duplicate_hamming_distance: int = 3
    simhash_band_count: int = 4
    skip_crawl_url_patterns: tuple[str, ...] = ()
    allow_article_url_patterns: tuple[str, ...] = ()
    deny_article_url_patterns: tuple[str, ...] = ()
    deny_title_keywords: tuple[str, ...] = ()
    drop_text_patterns: tuple[str, ...] = ()
    extraction: ExtractionRules = field(default_factory=ExtractionRules)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "SiteRules":
        seed_urls = data.get("seed_urls")
        if seed_urls is None:
            legacy_seed_url = data.get("seed_url")
            if legacy_seed_url is None:
                raise KeyError("Either 'seed_urls' or legacy 'seed_url' must be provided.")
            seed_urls = [legacy_seed_url]

        normalized_seed_urls: list[str] = []
        seen_seed_urls: set[str] = set()
        for value in seed_urls:
            url = str(value).strip()
            if not url or url in seen_seed_urls:
                continue
            seen_seed_urls.add(url)
            normalized_seed_urls.append(url)
        if not normalized_seed_urls:
            raise ValueError("seed_urls must contain at least one non-empty URL.")

        return cls(
            seed_urls=tuple(normalized_seed_urls),
            allowed_domains=tuple(data["allowed_domains"]),
            force_response_encoding=data.get("force_response_encoding", "utf-8"),
            min_uyghur_letters=int(data.get("min_uyghur_letters", 30)),
            near_duplicate_hamming_distance=int(data.get("near_duplicate_hamming_distance", 3)),
            simhash_band_count=int(data.get("simhash_band_count", 4)),
            skip_crawl_url_patterns=tuple(data.get("skip_crawl_url_patterns", ())),
            allow_article_url_patterns=tuple(data.get("allow_article_url_patterns", ())),
            deny_article_url_patterns=tuple(data.get("deny_article_url_patterns", ())),
            deny_title_keywords=tuple(data.get("deny_title_keywords", ())),
            drop_text_patterns=tuple(data.get("drop_text_patterns", ())),
            extraction=ExtractionRules.from_dict(data.get("extraction")),
        )

    @property
    def seed_url(self) -> str:
        return self.seed_urls[0]

    @classmethod
    def from_path(cls, path: str | Path) -> "SiteRules":
        config_path = Path(path)
        payload = json.loads(config_path.read_text(encoding="utf-8"))
        return cls.from_dict(payload)

    @cached_property
    def compiled_skip_crawl_url_patterns(self) -> tuple[re.Pattern[str], ...]:
        return tuple(re.compile(pattern, re.IGNORECASE) for pattern in self.skip_crawl_url_patterns)

    @cached_property
    def compiled_allow_article_url_patterns(self) -> tuple[re.Pattern[str], ...]:
        return tuple(re.compile(pattern, re.IGNORECASE) for pattern in self.allow_article_url_patterns)

    @cached_property
    def compiled_deny_article_url_patterns(self) -> tuple[re.Pattern[str], ...]:
        return tuple(re.compile(pattern, re.IGNORECASE) for pattern in self.deny_article_url_patterns)


def load_site_rules(path: str | Path) -> SiteRules:
    return SiteRules.from_path(path)
