import os
import secrets
import unittest
from unittest.mock import patch
from werkzeug.datastructures import Authorization
from app import create_app


class FakeProvider:
    def detect(self, sample):
        return "fr"

    def translate(self, words, language):
        return ["traduction" for word in words]


class ContractTests(unittest.TestCase):
    def setUp(self):
        secret = secrets.token_hex(32)
        environment = patch.dict(os.environ, NLP_SERVICE_SECRET=secret)
        environment.start()
        self.addCleanup(environment.stop)
        self.auth = Authorization("basic", {"username": "backend", "password": secret})
        self.client = create_app(FakeProvider).test_client()

    def post(self, text):
        return self.client.post("/translate", data={"article": text}, auth=self.auth)

    def test_unicode_contract(self):
        text = "Éthique, éthique et énergie."
        body = self.post(text).get_json()
        self.assertEqual(body["article"], text)
        self.assertEqual({term["word"] for term in body["terms"]}, {"éthique", "énergie"})
        self.assertEqual(body["target_language"], "ar")

    def test_auth_validation_and_limits(self):
        self.assertEqual(self.client.post("/translate").status_code, 401)
        self.assertEqual(self.client.get("/translate").status_code, 405)
        self.assertEqual(self.post(" ").status_code, 422)
        self.assertEqual(self.post("a"*50001).status_code, 422)
        self.assertEqual(self.post("😀"*50000).status_code, 200)
        for index in range(29):
            self.assertEqual(self.post("123").status_code, 200)
        self.assertEqual(self.post("123").status_code, 429)

    def test_provider_failure(self):
        with patch.object(FakeProvider, "translate", side_effect=RuntimeError("private")):
            response = self.post("Énergie")
        self.assertEqual(response.status_code, 502)
        self.assertNotIn(b"private", response.data)
