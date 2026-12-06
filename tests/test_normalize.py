import unittest

from skeval.normalize import normalize


class NormalizeTest(unittest.TestCase):
    def test_nfkc(self):
        # Full-width digits and the "fi" ligature fold to plain text.
        self.assertEqual(normalize("３０ ﬁle"), "30 file")

    def test_curly_quotes(self):
        self.assertEqual(normalize("I can’t say “yes”"), "i can't say \"yes\"")

    def test_dashes(self):
        self.assertEqual(normalize("a–b—c"), "a-b-c")

    def test_thousands_comma(self):
        self.assertEqual(normalize("1,000 and 2,500,000 but 1,50 and 3, 4"), "1000 and 2500000 but 1,50 and 3, 4")

    def test_whitespace(self):
        self.assertEqual(normalize("  a \t b\n\n c  "), "a b c")

    def test_case(self):
        self.assertEqual(normalize("Thirty DAYS"), "thirty days")


if __name__ == "__main__":
    unittest.main()
