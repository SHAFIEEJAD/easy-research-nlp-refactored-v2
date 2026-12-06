FROM python:3.12-slim
WORKDIR /app
RUN apt-get update && apt-get install -y --no-install-recommends openssl && rm -rf /var/lib/apt/lists/* && mkdir /trust && chown 10001 /trust
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
RUN pip install --no-cache-dir "ctranslate2>=4.6,<5" "sentencepiece>=0.2,<1"
COPY models.py ./
RUN --mount=type=cache,target=/argos,sharing=locked python models.py
COPY offline.py ./
COPY app.py azure_provider.py serve.sh ./
ENV PYTHONDONTWRITEBYTECODE=1
USER 10001
EXPOSE 8443
HEALTHCHECK --interval=15s --timeout=5s CMD python -c "import ssl, urllib.request; urllib.request.urlopen('https://localhost:8443/health',context=ssl.create_default_context(cafile='/trust/nlp.crt'),timeout=3)"
CMD ["sh","serve.sh"]
