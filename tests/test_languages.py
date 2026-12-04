import unittest

from utter.cleanup import clean
from utter.languages import ROMAN_URDU, choices, looks_english, multilingual_model, needs_multilingual
from utter.roman import devanagari_to_roman


class LanguageAwareCleanupTests(unittest.TestCase):
    def test_english_unchanged(self):
        self.assertEqual(clean("um so I I think uh we should ship it"), "So I think we should ship it.")
        self.assertEqual(clean("um so I I think uh we should ship it", language="en"),
                         "So I think we should ship it.")

    def test_other_languages_keep_their_words(self):
        self.assertEqual(clean("er hat es gesagt", language="de"), "er hat es gesagt")    # German "er" = he
        self.assertEqual(clean("i libri sono qui", language="it"), "i libri sono qui")    # Italian "i" = the

    def test_urdu_script(self):
        self.assertEqual(clean("وہ دھیرے دھیرے چل رہا ہے", language="ur"), "وہ دھیرے دھیرے چل رہا ہے۔")
        self.assertEqual(clean("کیا حال ہے؟", language="ur"), "کیا حال ہے؟")
        self.assertEqual(clean("پہلی بات نئی لائن دوسری بات", language="ur"), "پہلی بات\nدوسری بات۔")

    def test_roman_urdu(self):
        self.assertEqual(clean("um kya haal hai", language=ROMAN_URDU), "Kya haal hai.")
        self.assertEqual(clean("woh dheere dheere chal raha hai", language=ROMAN_URDU),
                         "Woh dheere dheere chal raha hai.")                             # reduplication kept
        self.assertEqual(clean("pehli baat new line doosri baat", language=ROMAN_URDU), "Pehli baat\nDoosri baat.")
        self.assertEqual(clean("pehli baat nayi line doosri baat", language=ROMAN_URDU), "Pehli baat\nDoosri baat.")


class RomanTests(unittest.TestCase):
    def test_devanagari_to_chat_roman(self):
        self.assertEqual(devanagari_to_roman("क्या हाल है?"), "kya haal hai?")
        self.assertEqual(devanagari_to_roman("मैं ठीक हूँ।"), "main theek hoon.")
        self.assertEqual(devanagari_to_roman("खाना खा लिया?"), "khana kha liya?")
        self.assertEqual(devanagari_to_roman("समझना ज़्यादा मतलब"), "samajhna zyada matlab")
        self.assertEqual(devanagari_to_roman("Wi-Fi ठीक है"), "Wi-Fi theek hai")

    def test_translation_detector(self):
        self.assertTrue(looks_english("The police has said that the body has been there for about a day."))
        self.assertFalse(looks_english("Police ne kaha ke lagta hai, aaj takriban ek din se waha par hai."))
        self.assertFalse(looks_english("Kya haal hai?"))
        self.assertFalse(looks_english("Meeting cancel ho gayi hai"))


class ModelChoiceTests(unittest.TestCase):
    def test_models(self):
        self.assertEqual(multilingual_model("small.en"), "small")
        self.assertEqual(multilingual_model("large-v3"), "large-v3")
        self.assertTrue(needs_multilingual("ur"))
        self.assertTrue(needs_multilingual(ROMAN_URDU))
        self.assertTrue(needs_multilingual(None))
        self.assertFalse(needs_multilingual("en"))

    def test_choices(self):
        codes = [c for c, _ in choices()]
        self.assertEqual(codes[:4], ["en", "ur", ROMAN_URDU, ""])
        self.assertEqual(len(codes), len(set(codes)))
        self.assertGreater(len(codes), 95)


if __name__ == "__main__":
    unittest.main()
