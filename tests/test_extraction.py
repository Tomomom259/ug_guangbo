import unittest

from scrapy.http import TextResponse

from ug_guangbo.extraction import PageExtractor
from ug_guangbo.site_config import SiteRules
from ug_guangbo.text_utils import build_fallback_title

UYGHUR_TITLE = "\u0631\u06d5\u0626\u0649\u0633 \u0634\u0649 \u062c\u0649\u0646\u067e\u0649\u06ad\u0646\u0649\u06ad \u062c\u06c7\u06ad\u06af\u0648 - \u0626\u0627\u0645\u06d0\u0631\u0649\u0643\u0627 \u064a\u0627\u0634\u0644\u0649\u0631\u0649\u062f\u0649\u0646 \u0643\u06c8\u062a\u0643\u06d5\u0646 \u06c8\u0645\u0649\u062f\u0649"
UYGHUR_PARAGRAPH_1 = (
    "\u06f4 - \u0626\u0627\u064a\u0646\u0649\u06ad \u06f1\u06f0 - \u0643\u06c8\u0646\u0649\u060c \u062f\u06c6\u0644\u06d5\u062a "
    "\u0631\u06d5\u0626\u0649\u0633\u0649 \u0634\u0649 \u062c\u0649\u0646\u067e\u0649\u06ad \u062c\u06c7\u06ad\u06af\u0648 - "
    "\u0626\u0627\u0645\u06d0\u0631\u0649\u0643\u0627 \u00ab\u062a\u0649\u0643\u062a\u0627\u0643 \u062a\u0648\u067e "
    "\u062f\u0649\u067e\u0644\u0648\u0645\u0627\u062a\u0649\u064a\u06d5\u0633\u0649\u00bb\u0646\u0649\u06ad \u06f5\u06f5 "
    "\u064a\u0649\u0644\u0644\u0649\u0642\u0649\u0646\u0649 \u062e\u0627\u062a\u0649\u0631\u0649\u0644\u06d5\u0634 "
    "\u064a\u0649\u063a\u0649\u0646\u0649 \u06be\u06d5\u0645 \u062c\u06c7\u06ad\u06af\u0648 - \u0626\u0627\u0645\u06d0\u0631\u0649\u0643\u0627 "
    "\u064a\u0627\u0634 - \u06c6\u0633\u0645\u06c8\u0631\u0644\u06d5\u0631 \u062a\u06d5\u0646\u062a\u06d5\u0631\u0628\u0649\u064a\u06d5 "
    "\u0626\u0627\u0644\u0645\u0627\u0634\u062a\u06c7\u0631\u06c7\u0634 \u064a\u06c8\u0631\u06c8\u0634\u0644\u06c8\u0643 "
    "\u067e\u0627\u0626\u0627\u0644\u0649\u064a\u0649\u062a\u0649\u0646\u0649\u06ad \u0628\u0627\u0634\u0644\u0649\u0646\u0649\u0634 "
    "\u0645\u06c7\u0631\u0627\u0633\u0649\u0645\u0649\u063a\u0627 \u062a\u06d5\u0628\u0631\u0649\u0643 \u062e\u06d0\u062a\u0649 \u06d5\u06cb\u06d5\u062a\u0649\u067e."
)
UYGHUR_PARAGRAPH_2 = (
    "\u00ab\u0626\u0649\u0643\u0643\u0649 \u062f\u06c6\u0644\u06d5\u062a\u0646\u0649\u06ad \u06be\u06d5\u0631\u0642\u0627\u064a\u0633\u0649 "
    "\u0633\u0627\u06be\u06d5\u0644\u06d5\u0631\u0649\u062f\u0649\u0643\u0649 \u0632\u0627\u062a\u0644\u0627\u0631\u060c \u0628\u06c6\u0644\u06c7\u067e\u0645\u06c7 "
    "\u064a\u0627\u0634 \u06d5\u06cb\u0644\u0627\u062f\u0644\u0627\u0631\u0646\u0649\u06ad \u062a\u0627\u0631\u0649\u062e\u062a\u0649\u0646 "
    "\u06d5\u0642\u0649\u0644 - \u067e\u0627\u0631\u0627\u0633\u06d5\u062a \u06be\u06d5\u0645 \u0643\u06c8\u0686 \u0642\u0648\u0628\u06c7\u0644 "
    "\u0642\u0649\u0644\u0649\u067e\u060c \u0626\u0627\u0644\u0645\u0627\u0634\u062a\u06c7\u0631\u06c7\u0634\u060c \u06be\u06d5\u0645\u0643\u0627\u0631\u0644\u0649\u0634\u0649\u0634 "
    "\u062f\u0627\u06cb\u0627\u0645\u0649\u062f\u0627 \u06c6\u0632\u0626\u0627\u0631\u0627 \u0686\u06c8\u0634\u06d5\u0646\u0649\u067e\u060c "
    "\u062f\u0648\u0633\u062a\u0644\u06c7\u0642 \u0631\u0649\u0634\u062a\u0649\u0646\u0649 \u0628\u0649\u0631\u0644\u0649\u0643\u062a\u06d5 "
    "\u0686\u0649\u06ad\u0649\u062a\u0649\u067e \u0628\u06d5\u0631\u0649\u0634\u0649 \u0643\u06d0\u0631\u06d5\u0643\u00bb."
)

SAMPLE_HTML = f"""
<!DOCTYPE html>
<html>
<head>
  <meta charset="UTF-8" />
  <meta name="pagetype" content="1" />
  <meta name="publishdate" content="2026-04-12" />
  <title>中国维吾尔语广播网</title>
</head>
<body>
  <div class="content">
    <div class="article">
      <div class="subject">
        <h2>{UYGHUR_TITLE}</h2>
        <div class="source">
          <span>مەنبەسى:جۇڭگو ئۇيغۇرچە رادىيو تورى | يوللانغان ۋاقىت: 2026-04-12 10:24</span>
        </div>
      </div>
      <div class="articleMain">
        <div class="TRS_Editor">
          <p>{UYGHUR_PARAGRAPH_1}</p>
          <p>{UYGHUR_PARAGRAPH_2}</p>
        </div>
      </div>
      <div id="title_desc"><h1>{UYGHUR_TITLE}</h1></div>
    </div>
  </div>
  <div class="footer">Copyright 2026</div>
</body>
</html>
"""

SAMPLE_HTML_NO_TITLE = f"""
<!DOCTYPE html>
<html>
<head>
  <meta charset="UTF-8" />
  <meta name="pagetype" content="1" />
  <meta name="publishdate" content="2026-04-12" />
</head>
<body>
  <div class="content">
    <div class="article">
      <div class="articleMain">
        <div class="TRS_Editor">
          <p>{UYGHUR_PARAGRAPH_1}</p>
          <p>{UYGHUR_PARAGRAPH_2}</p>
        </div>
      </div>
    </div>
  </div>
</body>
</html>
"""


class ExtractionTestCase(unittest.TestCase):
    def setUp(self) -> None:
        self.site_rules = SiteRules.from_dict(
            {
                "seed_url": "http://www.uycnr.com/",
                "allowed_domains": ["uycnr.com"],
                "force_response_encoding": "utf-8",
                "min_uyghur_letters": 10,
                "allow_article_url_patterns": ["/[A-Za-z0-9_-]+/\\d{6}/t\\d{8}_\\d+\\.html$"],
                "deny_article_url_patterns": ["/index(?:_\\d+)?\\.html(?:\\?.*)?$"],
                "drop_text_patterns": [],
                "extraction": {
                    "article_meta_values": ["1"],
                    "title_selectors": ["div.subject h2::text", "#title_desc h1::text"],
                    "publish_time_selectors": [
                        "meta[name='publishdate']::attr(content)",
                        "div.source span::text",
                    ],
                    "content_selectors": ["div.articleMain", "div.TRS_Editor"],
                    "paragraph_selectors": ["p", "li", "blockquote"],
                    "remove_selectors": ["div.source", "div.footer", "div#title_desc"],
                },
            }
        )
        self.extractor = PageExtractor(self.site_rules)

    def test_extract_page_returns_cleaned_article(self):
        response = TextResponse(
            url="http://www.uycnr.com/2019ttxw/202604/t20260412_1530446.html",
            body=SAMPLE_HTML.encode("utf-8"),
            encoding="utf-8",
        )
        result = self.extractor.extract_page(response)

        self.assertTrue(result.is_article)
        self.assertEqual(result.title, UYGHUR_TITLE)
        self.assertEqual(result.publish_time, "2026-04-12")
        self.assertIn(UYGHUR_PARAGRAPH_1, result.extracted_text)
        self.assertEqual(result.cleaned_text, f"{UYGHUR_PARAGRAPH_1}\n\n{UYGHUR_PARAGRAPH_2}")

    def test_extract_page_without_title_uses_fallback_and_keeps_article(self):
        response = TextResponse(
            url="http://www.uycnr.com/2019ttxw/202604/t20260412_1530446.html",
            body=SAMPLE_HTML_NO_TITLE.encode("utf-8"),
            encoding="utf-8",
        )
        result = self.extractor.extract_page(response)

        self.assertTrue(result.is_article)
        self.assertEqual(result.title, build_fallback_title(UYGHUR_PARAGRAPH_1))


if __name__ == "__main__":
    unittest.main()
