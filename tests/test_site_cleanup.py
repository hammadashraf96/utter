"""The website's demo (docs/clean.js) must give the same result as utter/cleanup.py. Skipped without Node.js."""
import json
import shutil
import subprocess
import unittest
from pathlib import Path

from utter.cleanup import clean

JS = Path(__file__).parent.parent / "docs" / "clean.js"
FIX = {"git hub": "GitHub", "c++": "C++"}
CASES = [
    ("um so I I think we should uh ship on friday", "en"),
    ("i think i'm ready, scratch that i need a day", "en"),
    ("first. second thing scratch that third thing is here", "en"),
    ("hi everyone new paragraph the build is fixed, new line thanks", "en"),
    ("the umbrella is here er hmm the the the end", "en"),
    ("push it to git hub and learn c++ ok", "en"),
    ("well ,, this is odd ,.  right", "en"),
    ("um", "en"), ("", "en"), ("yes ok", "en"), ("is it done?", "en"), ("and so my fellow americans,", "en"),
    ("um kal dheere dheere chalna nayi line phir ghar aa jana", "ur-Latn"),
    ("er theek hai naya paragraph chalo chalein", "ur-Latn"),
    ("کل ہم دیر سے آئیں گے نئی لائن کھانا تیار رکھنا", "ur"),
    ("کیا حال ہے ؟", "ur"), ("دھیرے دھیرے چلو نیا پیراگراف شکریہ", "ur"),
]


@unittest.skipUnless(shutil.which("node"), "needs Node.js")
class SiteCleanup(unittest.TestCase):
    def test_same_as_python(self):
        script = ("const clean=require(process.argv[1]);const [cases,replace]=JSON.parse(process.argv[2]);"
                  "console.log(JSON.stringify(cases.map(([t,language])=>clean(t,{language,replace}).text)))")
        out = subprocess.run(["node", "-e", script, str(JS), json.dumps([CASES, FIX])],
                             capture_output=True, text=True, check=True, encoding="utf-8")
        for (text, lang), got in zip(CASES, json.loads(out.stdout)):
            with self.subTest(text=text, lang=lang):
                self.assertEqual(got, clean(text, FIX, lang))


if __name__ == "__main__":
    unittest.main()
