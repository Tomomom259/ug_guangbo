import unittest

from ug_guangbo.pagination import build_channel_archive_urls, extract_pagination_urls


class PaginationTestCase(unittest.TestCase):
    def test_build_channel_archive_urls_generates_expected_links(self):
        urls = build_channel_archive_urls(
            page_url="http://www.uycnr.com/2019ttxw/",
            page_name="index",
            ext_name="html",
            page_count=3,
        )
        self.assertEqual(
            urls,
            {
                "http://www.uycnr.com/2019ttxw/index_1.html",
                "http://www.uycnr.com/2019ttxw/index_2.html",
            },
        )

    def test_extract_pagination_urls_detects_channel_page_script(self):
        script = 'pageHtml(4,0,"index","html");'
        urls = extract_pagination_urls(
            "http://www.uycnr.com/2019ttxw/",
            [script],
        )
        self.assertEqual(
            urls,
            {
                "http://www.uycnr.com/2019ttxw/index_1.html",
                "http://www.uycnr.com/2019ttxw/index_2.html",
                "http://www.uycnr.com/2019ttxw/index_3.html",
            },
        )


if __name__ == "__main__":
    unittest.main()
