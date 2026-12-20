import unittest

from utter.cleanup import clean


class CleanupTests(unittest.TestCase):
    def test_fillers_removed(self):
        self.assertEqual(clean("um so I think uh we should ship it"), "So I think we should ship it.")

    def test_repeated_words(self):
        self.assertEqual(clean("I I think the the board passed"), "I think the board passed.")

    def test_scratch_that(self):
        self.assertEqual(clean("Send it Monday. Actually Tuesday scratch that. Send it Wednesday."),
                         "Send it Monday. Send it Wednesday.")

    def test_new_line_and_paragraph(self):
        self.assertEqual(clean("hello new line world new paragraph thanks a lot"),
                         "Hello\nWorld\n\nThanks a lot.")

    def test_spacing_and_capitals(self):
        self.assertEqual(clean("the test passed , then i checked yield ."), "The test passed, then I checked yield.")

    def test_trailing_comma_becomes_period(self):
        self.assertEqual(clean("and so my friends,"), "And so my friends.")

    def test_short_text_no_forced_period(self):
        self.assertEqual(clean("thanks"), "Thanks")

    def test_replacements(self):
        self.assertEqual(clean("push it to git hub", {"git hub": "GitHub"}), "Push it to GitHub.")

    def test_words_containing_filler_letters_survive(self):
        self.assertEqual(clean("the umbrella and the hummingbird"), "The umbrella and the hummingbird.")

    def test_empty(self):
        self.assertEqual(clean("   "), "")
        self.assertEqual(clean("um uh"), "")


if __name__ == "__main__":
    unittest.main()
