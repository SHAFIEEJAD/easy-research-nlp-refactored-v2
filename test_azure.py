import unittest
from unittest.mock import patch
from azure_provider import AzureProvider


class AzureTests(unittest.TestCase):
    @patch.dict("os.environ", {"AZURE_TRANSLATOR_KEY":"fixture","AZURE_TRANSLATOR_REGION":"westeurope"})
    @patch("azure_provider.HTTPSConnection")
    def test_detect_translate_and_reject_redirect(self, connect):
        conn = connect.return_value
        response = conn.getresponse.return_value
        response.status = 200
        response.read.side_effect = [b'[{"language":"en"}]', b'[{"translations":[{"text":"term"}]}]']
        api = AzureProvider()
        self.assertEqual(api.detect("research"), "en")
        self.assertEqual(api.translate(["research"], "en"), ["term"])
        self.assertIn("to=ar", conn.request.call_args.args[1])
        self.assertEqual(conn.request.call_args.args[3]["Ocp-Apim-Subscription-Region"], "westeurope")
        response.status = 302
        with self.assertRaises(ValueError):
            api.detect("research")
