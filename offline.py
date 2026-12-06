from functools import lru_cache
from pathlib import Path
from threading import Lock
import re

_lock = Lock()


@lru_cache(maxsize=2)
def model(pair):
    import ctranslate2
    import sentencepiece
    path = Path('/models') / pair
    return (ctranslate2.Translator(str(path / 'model'), device='cpu',
                                   compute_type='int8', intra_threads=2),
            sentencepiece.SentencePieceProcessor(model_file=str(path / 'sentencepiece.model')))


def run(pair, texts):
    engine, tokenizer = model(pair)
    tokens = [tokenizer.encode(t, out_type=str) for t in texts]
    rows = engine.translate_batch(tokens, beam_size=4, max_decoding_length=24)
    return [tokenizer.decode(row.hypotheses[0]).strip() for row in rows]


class OfflineProvider:
    def detect(self, sample):
        from wordfreq import zipf_frequency
        words = re.findall(r"[^\W\d_]+", sample.lower())
        if not words:
            return 'en'
        if sum(bool(re.search(r"[\u0600-\u06ff]", w)) for w in words) >= len(words)/2:
            return 'ar'
        return max(('en','fr'), key=lambda lang: sum(zipf_frequency(w, lang) for w in words))

    def translate(self, words, language):
        with _lock:
            if language == 'fr':
                words = run('fr_en', words)
            return run('en_ar', words)
