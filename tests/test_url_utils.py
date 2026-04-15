import unittest

from ug_guangbo.site_config import SiteRules
from ug_guangbo.url_utils import (
    build_follow_url,
    extract_follow_urls_from_scripts,
    normalize_url,
    should_skip_crawl,
)


class UrlUtilsTestCase(unittest.TestCase):
    def setUp(self) -> None:
        self.site_rules = SiteRules.from_dict(
            {
                "seed_url": "http://www.uycnr.com/",
                "allowed_domains": ["uycnr.com"],
                "skip_crawl_url_patterns": ["/search", "/2019sjd/", "^https?://(?:www\\.)?cnr\\.cn/"],
                "allow_article_url_patterns": ["/[A-Za-z0-9_-]+/\\d{6}/t\\d{8}_\\d+\\.html$"],
                "deny_article_url_patterns": ["/index(?:_\\d+)?\\.html(?:\\?.*)?$"],
                "drop_text_patterns": [],
                "extraction": {},
            }
        )

    def test_normalize_url_strips_fragment_and_query_but_keeps_http(self):
        url = "http://www.uycnr.com/2019ttxw/202604/t20260412_1530446.html?foo=bar#section"
        self.assertEqual(
            normalize_url(url),
            "http://www.uycnr.com/2019ttxw/202604/t20260412_1530446.html",
        )

    def test_should_skip_crawl_filters_search_urls(self):
        self.assertTrue(should_skip_crawl("http://www.uycnr.com/search?q=test", self.site_rules))

    def test_build_follow_url_keeps_same_domain(self):
        url = build_follow_url(
            "http://www.uycnr.com/2019ttxw/",
            "./202604/t20260412_1530446.html",
            self.site_rules,
        )
        self.assertEqual(url, "http://www.uycnr.com/2019ttxw/202604/t20260412_1530446.html")

    def test_extract_follow_urls_from_scripts_finds_inline_page_urls(self):
        script_texts = [
            """
            var articleUrl = "./202604/t20260412_1530446.html";
            window.open("http://www.uycnr.com/gnxw/202604/t20260412_1530443.html");
            """
        ]
        urls = extract_follow_urls_from_scripts(
            "http://www.uycnr.com/2019ttxw/",
            script_texts,
            self.site_rules,
        )
        self.assertEqual(
            urls,
            {
                "http://www.uycnr.com/2019ttxw/202604/t20260412_1530446.html",
                "http://www.uycnr.com/gnxw/202604/t20260412_1530443.html",
            },
        )

    def test_extract_follow_urls_from_scripts_unescapes_common_json_urls(self):
        script_texts = [
            'var articleUrl = "http:\\/\\/www.uycnr.com\\/gnxw\\/202604\\/t20260412_1530443.html";'
        ]
        urls = extract_follow_urls_from_scripts(
            "http://www.uycnr.com/",
            script_texts,
            self.site_rules,
        )
        self.assertEqual(
            urls,
            {"http://www.uycnr.com/gnxw/202604/t20260412_1530443.html"},
        )

    def test_extract_follow_urls_from_scripts_ignores_skipped_urls(self):
        script_texts = [
            """
            var searchUrl = "/search?q=test";
            var externalUrl = "http://www.cnr.cn/service/xwmt/";
            """
        ]
        urls = extract_follow_urls_from_scripts(
            "http://www.uycnr.com/",
            script_texts,
            self.site_rules,
        )
        self.assertEqual(urls, set())


if __name__ == "__main__":
    unittest.main()
