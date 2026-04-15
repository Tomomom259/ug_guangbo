import unittest

from ug_guangbo.dedup import band_keys, hamming_distance, is_near_duplicate, simhash_hex


class DedupTestCase(unittest.TestCase):
    def test_simhash_is_stable_for_same_text(self):
        text = "this is a sample sentence. this is another sentence."
        self.assertEqual(simhash_hex(text), simhash_hex(text))

    def test_band_keys_match_band_count(self):
        keys = band_keys("0123456789abcdef", band_count=4)
        self.assertEqual(len(keys), 4)

    def test_hamming_distance_zero_for_same_value(self):
        value = simhash_hex("this is a sample")
        self.assertEqual(hamming_distance(value, value), 0)

    def test_near_duplicate_detects_small_variation(self):
        first = simhash_hex("this is a sample sentence. this is the second sentence.")
        second = simhash_hex("this is a sample sentence. this is another second sentence.")
        self.assertTrue(is_near_duplicate(first, 56, [(second, 64)], threshold=16))


if __name__ == "__main__":
    unittest.main()
