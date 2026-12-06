# Easy Research NLP v2

A Python service that builds an Arabic glossary of uncommon words in a research article. It preserves the original text and returns structured JSON for safe rendering as text. It uses Google Cloud Translation v3 for language detection and batched translation, and wordfreq for language-specific rarity. For languages without frequency data it selects by frequency within the article. The legacy notebooks, CORE proxy, downloaded keys and Windows environment are excluded.

## Connect Laravel

Clients still call the Laravel endpoint `POST /api/articles/translate` with their Sanctum bearer token and an `article` string. The backend forwards one URL-encoded form field called `article` to `POST /translate`. Articles may contain up to 50,000 Unicode characters. Search stays in Laravel, which contacts CORE directly. Local article CRUD also stays in Laravel.

The published Laravel client accepts a full HTTPS URL and uses Guzzle. Configure HTTP Basic credentials in the Laravel deployment secret `TRANSLATION_SERVICE_URL=https://backend:<random-hex-secret>@nlp.example.org/translate`. Set the matching `NLP_SERVICE_SECRET` on the Python service. Generate at least 32 random bytes, encoded as hex. Never log the full URL or include it in frontend configuration. The user’s Sanctum token stays in Laravel. Refresh Laravel's config cache after changing the URL. Use a valid TLS certificate, restrict ingress to the backend and redact authorization headers and URL userinfo from infrastructure logs.

A successful response has `article`, `source_language`, `target_language`, and `terms`. Each term has `word` and `translation`. An article without eligible words returns an empty list. Render values as plain text. The service validates form input, caps requests and batch size, and returns generic JSON errors. Laravel maps unsuccessful upstream responses to its own gateway error.

## Run

Use Python 3.12. Create and activate a virtual environment and run `python -m pip install -r requirements.txt`. Set `GOOGLE_CLOUD_PROJECT` and attach a least-privilege runtime service account with Cloud Translation access. Enable the Translation API. No key file is needed. Language detection sends at most 500 characters to Google and translation sends at most 30 selected terms.

Start with `waitress-serve --listen=127.0.0.1:8080 app:app` behind a private HTTPS reverse proxy. Keep debug off. Set provider quotas and budget alerts. The process permits 30 authorized requests per minute across callers. Use a shared gateway quota when running multiple processes or replicas.

Run `python -m unittest -v`. CI also exercises the published Laravel client over HTTPS against this service with a fake provider. It does not need Google credentials. This repository publishes source only.

## Offline Docker provider

Set TRANSLATION_PROVIDER=offline. The image downloads checksum-pinned [Argos models](https://github.com/argosopentech/argospm-index) during build and uses CTranslate2 on CPU. No provider credentials or runtime downloads. English goes directly to Arabic. French goes through English. Source selection uses word frequencies and an Arabic script check. Other languages are unsupported and may be misidentified. Glossary entries are machine guesses without sentence context.

Run tests with the source mounted at /app and networking disabled in the built image using python -m unittest discover.
