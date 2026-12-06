import hmac
import os
import re
import time
import unicodedata
from collections import Counter, deque
from threading import Lock

from flask import Flask, jsonify, request
from werkzeug.exceptions import HTTPException


class GoogleProvider:
    def __init__(self):
        from google.cloud import translate_v3
        self.client = translate_v3.TranslationServiceClient()
        self.parent = "projects/{}/locations/global".format(os.environ["GOOGLE_CLOUD_PROJECT"])

    def detect(self, sample):
        result = self.client.detect_language(parent=self.parent, content=sample, mime_type="text/plain", timeout=4, retry=None)
        return result.languages[0].language_code

    def translate(self, words, language):
        result = self.client.translate_text(parent=self.parent, contents=words, source_language_code=language,
                                            target_language_code="ar", mime_type="text/plain", timeout=7, retry=None)
        return [item.translated_text for item in result.translations]


def glossary(article, provider_factory):
    from wordfreq import available_languages, zipf_frequency
    tokens = re.findall(r"[^\W\d_]+", unicodedata.normalize("NFC", article), re.UNICODE)
    counts = Counter(token.casefold() for token in tokens if 4 <= len(token) <= 64)
    result = dict(article=article, source_language=None, target_language="ar", terms=[])
    if not counts:
        return result
    provider = provider_factory()
    language = provider.detect(article.strip()[:500])
    result["source_language"] = language
    if language.split("-")[0] == "ar":
        return result
    base = language.split("-")[0]
    known = base in available_languages()
    words = sorted(counts, key=lambda word: (zipf_frequency(word, base) if known else counts[word], word))
    words = words[:min(30, max(5, len(tokens) // 20))]
    translations = provider.translate(words, language)
    if len(words) != len(translations) or not all(isinstance(value, str) and value for value in translations):
        raise ValueError("Invalid translation response")
    result["terms"] = [dict(word=word, translation=value) for word, value in zip(words, translations)]
    return result


def create_app(provider_factory=GoogleProvider):
    app = Flask(__name__)
    app.config.update(MAX_CONTENT_LENGTH=650000, MAX_FORM_MEMORY_SIZE=650000)
    recent = deque()
    lock = Lock()

    @app.errorhandler(HTTPException)
    def http_error(error):
        return jsonify(error=error.name), error.code

    @app.post("/translate")
    def translate():
        secret = os.environ.get("NLP_SERVICE_SECRET", "")
        if len(secret) < 32:
            return jsonify(error="Service unavailable"), 503
        auth = request.authorization
        if not auth or auth.type != "basic" or auth.username != "backend" or not hmac.compare_digest((auth.password or "").encode(), secret.encode()):
            return jsonify(error="Unauthorized"), 401
        if request.mimetype != "application/x-www-form-urlencoded":
            return jsonify(error="Expected form data"), 415
        values = request.form.getlist("article")
        if len(values) != 1 or not values[0].strip() or len(values[0]) > 50000:
            return jsonify(error="One nonempty article of at most 50000 characters is required"), 422
        with lock:
            now = time.monotonic()
            while recent and recent[0] <= now - 60:
                recent.popleft()
            if len(recent) >= 30:
                return jsonify(error="Rate limit exceeded"), 429
            recent.append(now)
        try:
            return jsonify(glossary(values[0], provider_factory))
        except Exception:
            return jsonify(error="Translation service unavailable"), 502

    return app


from azure_provider import AzureProvider
from offline import OfflineProvider

app = create_app({"offline": OfflineProvider, "azure": AzureProvider, "google": GoogleProvider}[os.getenv("TRANSLATION_PROVIDER", "google")])


@app.get("/health")
def health():
    return "ok"
