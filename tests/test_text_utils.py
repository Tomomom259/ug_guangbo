import unittest

from ug_guangbo.text_utils import (
    build_fallback_title,
    clean_article_text,
    clean_title,
    compute_exact_hash,
    contains_uyghur_text,
    extract_publish_time,
)

UYGHUR_TITLE = "\u0626\u06c7\u064a\u063a\u06c7\u0631 \u062e\u06d5\u06cb\u06d5\u0631"
UYGHUR_PARAGRAPH_1 = "\u0628\u06c7 \u06af\u06c7\u0632\u06d5\u0644 \u0628\u0649\u0631 \u062e\u06d5\u06cb\u06d5\u0631 \u067e\u0627\u0631\u0627\u06af\u0631\u0627\u067e\u0649."
UYGHUR_PARAGRAPH_2 = "\u0628\u06c7 \u0626\u0649\u0643\u0643\u0649\u0646\u0686\u0649 \u067e\u0627\u0631\u0627\u06af\u0631\u0627\u067e \u0628\u0648\u0644\u06c7\u067e \u0645\u06d5\u0632\u0645\u06c7\u0646 \u062f\u0627\u06cb\u0627\u0645\u0644\u0649\u0634\u0649\u062f\u06c7."


class TextUtilsTestCase(unittest.TestCase):
    def test_clean_title_removes_site_suffix(self):
        title = f"{UYGHUR_TITLE} ---01\u0645\u06c7\u06be\u0649\u0645 \u062e\u06d5\u06cb\u06d5\u0631\u0644\u06d5\u0631--2026-04-12--\u0634\u0649\u0646\u062c\u0627\u06ad \u06af\u06d0\u0632\u0649\u062a\u0649"
        self.assertEqual(clean_title(title), UYGHUR_TITLE)

    def test_clean_article_text_removes_noise_and_preserves_paragraphs(self):
        extracted = "\n".join(
            [
                "Copyright 2026",
                "",
                UYGHUR_PARAGRAPH_1,
                "",
                "\u062a\u0648\u0631 \u0628\u06d0\u062a\u0649\u0645\u0649\u0632\u062f\u0649\u0643\u0649 \u0645\u06d5\u0632\u0645\u06c7\u0646\u0644\u0627\u0631\u0646\u0649 \u0631\u06c7\u062e\u0633\u06d5\u062a\u0633\u0649\u0632 \u0643\u06c6\u0686\u06c8\u0631\u0645\u06d5\u06ad",
                "",
                UYGHUR_PARAGRAPH_2,
            ]
        )
        cleaned = clean_article_text(extracted)
        self.assertEqual(cleaned, f"{UYGHUR_PARAGRAPH_1}\n\n{UYGHUR_PARAGRAPH_2}")

    def test_contains_uyghur_text_filters_non_uyghur_text(self):
        self.assertTrue(contains_uyghur_text(UYGHUR_TITLE))
        self.assertFalse(contains_uyghur_text("Xinjiang Daily 2026-04-12"))

    def test_extract_publish_time_prefers_full_timestamp(self):
        publish_time = extract_publish_time("2026.04.12 10:30 source", "2026-04-12")
        self.assertEqual(publish_time, "2026-04-12 10:30")

    def test_compute_exact_hash_is_stable(self):
        self.assertEqual(compute_exact_hash(UYGHUR_TITLE), compute_exact_hash(UYGHUR_TITLE))

    def test_build_fallback_title_uses_first_uyghur_paragraph(self):
        fallback = build_fallback_title(f"Xinjiang Daily\n\n{UYGHUR_PARAGRAPH_1}\n\n{UYGHUR_PARAGRAPH_2}")
        self.assertEqual(fallback, UYGHUR_PARAGRAPH_1)


if __name__ == "__main__":
    unittest.main()
