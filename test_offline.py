import unittest
from pathlib import Path

from offline import OfflineProvider


@unittest.skipUnless(Path("/models/en_ar/model/model.bin").exists(), "Run inside built image")
class OfflineTests(unittest.TestCase):
    def test_glossary(self):
        provider = OfflineProvider()
        for word, lang in [("energy","en"), ("\u00e9nergie","fr")]:
            self.assertEqual(provider.detect(word), lang)
            self.assertIn("\u0637\u0627\u0642", provider.translate([word],lang)[0])
        self.assertEqual(provider.detect("\u0628\u062d\u0648\u062b"), "ar")
