from __future__ import annotations

import hashlib
import html
import re
import unicodedata
from functools import lru_cache
from typing import Iterable

ZERO_WIDTH_RE = re.compile(r"[\u200b\u200c\u200d\u2060\ufeff]")
INLINE_WHITESPACE_RE = re.compile(r"[ \t\f\v]+")
PUBLISH_TIME_RE = re.compile(
    r"(?P<year>\d{4})[./-](?P<month>\d{1,2})[./-](?P<day>\d{1,2})(?:\s+(?P<time>\d{1,2}:\d{2}))?"
)
TITLE_SITE_SUFFIX_RE = re.compile(
    r"\s*(?:---.*?--\d{4}-\d{2}-\d{2}--شىنجاڭ گېزىتى|(?:--+|[|_])\s*(?:شىنجاڭ گېزىتى|新疆日报).*)$",
    re.IGNORECASE,
)

DEFAULT_NOISE_PATTERNS = (
    r"^\s*Copyright\b",
    r"^\s*Email\s*:",
    r"^\s*Tel\s*:",
    r"^\s*تور بېتىمىزدىكى مەزمۇنلارنى رۇخسەتسىز كۆچۈرمەڭ\b",
)


def normalize_unicode(text: str | None) -> str:
    if not text:
        return ""
    normalized = html.unescape(text)
    normalized = unicodedata.normalize("NFKC", normalized)
    normalized = ZERO_WIDTH_RE.sub("", normalized)
    normalized = normalized.replace("\xa0", " ").replace("\u0640", "")
    normalized = normalized.replace("\\", " ")
    normalized = normalized.replace("\u25a1", " ").replace("\u25a0", " ").replace("\u2022", " ")
    return normalized


def normalize_inline_whitespace(text: str | None) -> str:
    normalized = normalize_unicode(text)
    normalized = normalized.replace("\r\n", "\n").replace("\r", "\n")
    normalized = normalized.replace("\n", " ")
    normalized = INLINE_WHITESPACE_RE.sub(" ", normalized)
    return normalized.strip()


def split_paragraphs(text: str | None) -> list[str]:
    normalized = normalize_unicode(text)
    normalized = normalized.replace("\r\n", "\n").replace("\r", "\n")

    paragraphs: list[str] = []
    current_lines: list[str] = []
    for raw_line in normalized.split("\n"):
        line = INLINE_WHITESPACE_RE.sub(" ", raw_line).strip()
        if not line:
            if current_lines:
                paragraphs.append(" ".join(current_lines).strip())
                current_lines = []
            continue
        current_lines.append(line)

    if current_lines:
        paragraphs.append(" ".join(current_lines).strip())
    return [paragraph for paragraph in paragraphs if paragraph]


def clean_title(title: str | None) -> str:
    normalized = normalize_inline_whitespace(title)
    if not normalized:
        return ""
    return TITLE_SITE_SUFFIX_RE.sub("", normalized).strip()


def build_fallback_title(text: str | None, max_length: int = 80) -> str:
    for paragraph in split_paragraphs(text):
        normalized = normalize_inline_whitespace(paragraph)
        if not normalized:
            continue
        if not contains_uyghur_text(normalized):
            continue
        if len(normalized) <= max_length:
            return normalized
        return normalized[:max_length].rstrip()
    return ""


def is_arabic_script_letter(character: str) -> bool:
    if not character:
        return False
    return "ARABIC" in unicodedata.name(character, "") and unicodedata.category(character).startswith("L")


def count_uyghur_letters(text: str | None) -> int:
    return sum(1 for character in (text or "") if is_arabic_script_letter(character))


def contains_uyghur_text(text: str | None, min_letters: int = 2) -> bool:
    return count_uyghur_letters(text) >= min_letters


@lru_cache(maxsize=64)
def compile_noise_patterns(extra_patterns: tuple[str, ...] = ()) -> tuple[re.Pattern[str], ...]:
    patterns = list(DEFAULT_NOISE_PATTERNS)
    patterns.extend(extra_patterns)
    return tuple(re.compile(pattern, re.IGNORECASE) for pattern in patterns)


def is_noise_paragraph(text: str, extra_patterns: Iterable[str] = ()) -> bool:
    compiled = compile_noise_patterns(tuple(extra_patterns))
    return any(pattern.search(text) for pattern in compiled)


def clean_article_text(extracted_text: str | None, extra_patterns: Iterable[str] = ()) -> str:
    cleaned_paragraphs: list[str] = []
    seen_paragraphs: set[str] = set()
    for paragraph in split_paragraphs(extracted_text):
        normalized = normalize_inline_whitespace(paragraph)
        normalized = normalized.strip("-|/\\[]()<> ")
        if not normalized:
            continue
        if is_noise_paragraph(normalized, tuple(extra_patterns)):
            continue
        if not contains_uyghur_text(normalized):
            continue
        if normalized in seen_paragraphs:
            continue
        seen_paragraphs.add(normalized)
        cleaned_paragraphs.append(normalized)
    return "\n\n".join(cleaned_paragraphs)


def extract_publish_time(*candidates: str | None) -> str:
    for candidate in candidates:
        normalized = normalize_inline_whitespace(candidate)
        if not normalized:
            continue
        match = PUBLISH_TIME_RE.search(normalized)
        if not match:
            continue
        year = match.group("year")
        month = match.group("month").zfill(2)
        day = match.group("day").zfill(2)
        clock = match.group("time")
        if clock:
            return f"{year}-{month}-{day} {clock}"
        return f"{year}-{month}-{day}"
    return ""


def compute_exact_hash(text: str) -> str:
    normalized = normalize_unicode(text).strip()
    return hashlib.sha256(normalized.encode("utf-8")).hexdigest()
