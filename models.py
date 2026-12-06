"""Install checksum-pinned Argos models during the Docker build only."""
import hashlib
from pathlib import Path
from urllib.request import urlretrieve
from zipfile import ZipFile

for pair, version, digest in [
    ("en_ar","1_0","e2a6e84337f7ebbb55f9dc61dcba3a861c0d786ae5a46fa198fd8d6473f5c775"),
    ("fr_en","1_9","3b3052fee6bb1e8e8e632a26a723eb2a2c7710dfe73ba61ffd9b83e85d4f14c1"),
]:
    archive = Path("/argos") / (pair.replace("_","") + ".zip")
    if not archive.exists():
        urlretrieve(f"https://argos-net.com/v1/translate-{pair}-{version}.argosmodel", archive)
    with archive.open("rb") as f:
        if hashlib.file_digest(f, "sha256").hexdigest() != digest:
            archive.unlink()
            raise ValueError("Model checksum mismatch")
    with ZipFile(archive) as z:
        for name in z.namelist():
            rel = name.partition("/")[2]
            if rel in {"README.md","metadata.json","sentencepiece.model","model/model.bin",
                       "model/config.json","model/shared_vocabulary.txt","model/shared_vocabulary.json"}:
                out = Path("/models") / pair / rel
                out.parent.mkdir(parents=True, exist_ok=True)
                out.write_bytes(z.read(name))
