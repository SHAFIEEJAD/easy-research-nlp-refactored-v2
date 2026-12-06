import json
import os
from http.client import HTTPSConnection
from urllib.parse import urlencode


class AzureProvider:
    def call(self, operation, texts, **params):
        headers = {"Content-Type": "application/json",
                   "Ocp-Apim-Subscription-Key": os.environ["AZURE_TRANSLATOR_KEY"]}
        region = os.getenv("AZURE_TRANSLATOR_REGION")
        if region and region != "global":
            headers["Ocp-Apim-Subscription-Region"] = region
        conn = HTTPSConnection("api.cognitive.microsofttranslator.com", timeout=5)
        try:
            path = "/" + operation + "?" + urlencode({"api-version": "3.0", **params})
            conn.request("POST", path, json.dumps([{"Text": t} for t in texts]), headers)
            response = conn.getresponse()
            if response.status != 200:
                raise ValueError("Translator unavailable")
            return json.loads(response.read(262144))
        finally:
            conn.close()

    def detect(self, sample):
        return self.call("detect", [sample])[0]["language"]

    def translate(self, words, language):
        rows = self.call("translate", words, **{"from": language, "to": "ar"})
        return [row["translations"][0]["text"] for row in rows]
