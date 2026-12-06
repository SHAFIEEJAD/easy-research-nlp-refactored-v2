#!/bin/sh
set -eu
umask 077
: "${NLP_SERVICE_SECRET:?}"
[ "${#NLP_SERVICE_SECRET}" -ge 32 ] || exit 1
case "${TRANSLATION_PROVIDER:-google}" in
  offline) ;;
  azure) : "${AZURE_TRANSLATOR_KEY:?}" ;;
  google) : "${GOOGLE_CLOUD_PROJECT:?}" ;;
  *) exit 1 ;;
esac
openssl req -x509 -newkey rsa:2048 -nodes -days 90 -subj /CN=nlp \
  -addext subjectAltName=DNS:nlp,DNS:localhost -keyout /tmp/key -out /trust/new.crt 2>/dev/null
chmod 644 /trust/new.crt
mv /trust/new.crt /trust/nlp.crt
# Restart under Compose before expiry to rotate the ephemeral private key.
exec timeout 5184000 gunicorn --bind :8443 --threads 4 --certfile /trust/nlp.crt --keyfile /tmp/key app:app
