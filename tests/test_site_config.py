import unittest

from ug_guangbo.site_config import SiteRules


class SiteConfigTestCase(unittest.TestCase):
    def test_from_dict_supports_multiple_seed_urls(self):
        rules = SiteRules.from_dict(
            {
                "seed_urls": [
                    "http://www.uycnr.com/",
                    "http://www.uycnr.com/2019ttxw/",
                    "http://www.uycnr.com/",
                ],
                "allowed_domains": ["uycnr.com"],
            }
        )
        self.assertEqual(
            rules.seed_urls,
            (
                "http://www.uycnr.com/",
                "http://www.uycnr.com/2019ttxw/",
            ),
        )
        self.assertEqual(rules.seed_url, "http://www.uycnr.com/")

    def test_from_dict_supports_legacy_seed_url(self):
        rules = SiteRules.from_dict(
            {
                "seed_url": "http://www.uycnr.com/",
                "allowed_domains": ["uycnr.com"],
            }
        )
        self.assertEqual(rules.seed_urls, ("http://www.uycnr.com/",))
        self.assertEqual(rules.seed_url, "http://www.uycnr.com/")


if __name__ == "__main__":
    unittest.main()
