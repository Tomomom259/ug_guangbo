from __future__ import annotations

from dataclasses import dataclass
from urllib.parse import urlparse

from lxml import html as lxml_html

from ug_guangbo.site_config import SiteRules
from ug_guangbo.text_utils import (
    build_fallback_title,
    clean_article_text,
    clean_title,
    count_uyghur_letters,
    extract_publish_time,
    normalize_inline_whitespace,
)
from ug_guangbo.url_utils import normalize_url


@dataclass
class PageExtractionResult:
    url: str
    normalized_url: str
    title: str
    publish_time: str
    extracted_text: str
    cleaned_text: str
    is_article: bool


class PageExtractor:
    def __init__(self, site_rules: SiteRules) -> None:
        self.site_rules = site_rules

    def force_response_encoding(self, response):
        if not self.site_rules.force_response_encoding:
            return response
        if response.encoding and response.encoding.lower() == self.site_rules.force_response_encoding.lower():
            return response
        return response.replace(body=response.body, encoding=self.site_rules.force_response_encoding)

    def extract_page(self, response) -> PageExtractionResult:
        normalized_url = normalize_url(response.url)
        document = self._build_document(response.text)
        if document is not None:
            self._remove_noise_nodes(document)

        title = clean_title(self._first_value(response, self.site_rules.extraction.title_selectors))
        publish_time = extract_publish_time(*self._all_values(response, self.site_rules.extraction.publish_time_selectors))
        content_node = self._select_content_node(document)
        extracted_text = self._extract_text(content_node)
        cleaned_text = clean_article_text(extracted_text, self.site_rules.drop_text_patterns)
        if not title:
            title = build_fallback_title(cleaned_text or extracted_text)
        is_article = self._is_article_page(response, normalized_url, title, cleaned_text, content_node is not None)

        return PageExtractionResult(
            url=response.url,
            normalized_url=normalized_url,
            title=title,
            publish_time=publish_time,
            extracted_text=extracted_text,
            cleaned_text=cleaned_text,
            is_article=is_article,
        )

    def _build_document(self, raw_html: str):
        if not raw_html:
            return None
        try:
            return lxml_html.fromstring(raw_html)
        except (ValueError, TypeError):
            return None

    def _all_values(self, response, selectors: tuple[str, ...]) -> list[str]:
        values: list[str] = []
        for selector in selectors:
            try:
                extracted = response.css(selector).getall()
            except ValueError:
                extracted = []
            values.extend(value for value in extracted if value)
        return values

    def _first_value(self, response, selectors: tuple[str, ...]) -> str:
        for value in self._all_values(response, selectors):
            normalized = normalize_inline_whitespace(value)
            if normalized:
                return normalized
        return ""

    def _remove_noise_nodes(self, document) -> None:
        for selector in self.site_rules.extraction.remove_selectors:
            try:
                nodes = document.cssselect(selector)
            except Exception:
                continue
            for node in nodes:
                parent = node.getparent()
                if parent is not None:
                    parent.remove(node)

    def _select_content_node(self, document):
        if document is None:
            return None

        configured_nodes = self._collect_nodes(document, self.site_rules.extraction.content_selectors)
        candidate = self._pick_best_node(configured_nodes)
        if candidate is not None:
            return candidate

        generic_candidates = document.xpath(
            "//article | //main | //section[count(.//p) >= 2] | //div[count(.//p) >= 2]"
        )
        return self._pick_best_node(generic_candidates)

    def _collect_nodes(self, document, selectors: tuple[str, ...]) -> list:
        nodes: list = []
        seen_ids: set[int] = set()
        for selector in selectors:
            try:
                current_nodes = document.cssselect(selector)
            except Exception:
                current_nodes = []
            for node in current_nodes:
                node_id = id(node)
                if node_id in seen_ids:
                    continue
                seen_ids.add(node_id)
                nodes.append(node)
        return nodes

    def _pick_best_node(self, nodes: list) -> object | None:
        best_node = None
        best_score = -1
        for node in nodes:
            text = normalize_inline_whitespace(" ".join(node.itertext()))
            if len(text) < 80:
                continue
            paragraph_count = len(node.xpath(".//p"))
            uyghur_letter_count = count_uyghur_letters(text)
            score = (uyghur_letter_count * 10) + (paragraph_count * 200) + min(len(text), 5000)
            if score > best_score:
                best_score = score
                best_node = node
        return best_node

    def _extract_text(self, node) -> str:
        if node is None:
            return ""

        paragraph_nodes = self._collect_nodes(node, self.site_rules.extraction.paragraph_selectors)
        paragraphs: list[str] = []
        for paragraph_node in paragraph_nodes:
            text = normalize_inline_whitespace(" ".join(paragraph_node.itertext()))
            if text:
                paragraphs.append(text)
        if paragraphs:
            return "\n\n".join(paragraphs)

        return normalize_inline_whitespace(" ".join(node.itertext()))

    def _is_article_page(
        self,
        response,
        normalized_url: str,
        title: str,
        cleaned_text: str,
        has_content_node: bool,
    ) -> bool:
        normalized_url_lower = normalized_url.lower()
        path = (urlparse(normalized_url).path or "").lower()
        if path in {"", "/"}:
            return False
        if any(pattern.search(normalized_url_lower) for pattern in self.site_rules.compiled_deny_article_url_patterns):
            return False
        if not has_content_node or not cleaned_text:
            return False
        if count_uyghur_letters(cleaned_text) < self.site_rules.min_uyghur_letters:
            return False
        if self.site_rules.deny_title_keywords:
            lowered_title = title.lower()
            if any(keyword.lower() in lowered_title for keyword in self.site_rules.deny_title_keywords):
                return False

        pagetype = normalize_inline_whitespace(response.css('meta[name="pagetype"]::attr(content)').get())
        if pagetype and pagetype in self.site_rules.extraction.article_meta_values:
            return True

        if any(pattern.search(path) for pattern in self.site_rules.compiled_allow_article_url_patterns):
            return True

        return False
