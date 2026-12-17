"""SN08 v1 handoff and file integrity checks."""
from hashlib import sha256
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
CONFIG = json.loads((HERE / "config.json").read_bytes())
BASE = ROOT / "artifacts/processed/e3_knowledge_v2/hai"
INPUTS = BASE / "inputs"
DATA = ROOT / "data/sn08-data" / CONFIG["dataset_revision"] / "processed/v1"


def digest(path):
    h = sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def save(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    content = (json.dumps(obj, ensure_ascii=False, allow_nan=False, indent=2) + "\n").encode()
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_bytes(content)
    tmp.replace(path)


def handoff(name):
    manifest = json.loads((DATA / "manifest.json").read_bytes())
    path = DATA / name
    if digest(path) != manifest["files"][name]:
        raise ValueError(f"Checksum mismatch: {name}")
    return path.read_text(encoding="utf-8-sig").removesuffix("\n").split("\n")


def sources(split):
    if split not in ("dev", "test"):
        raise ValueError(split)
    ids = handoff(split + ".ids")
    src = handoff(split + ".cn")
    if ids != [f"{split}_{i:06d}" for i in range(1, 511)] or len(src) != 510 or not all(src):
        raise ValueError(f"Inconsistent IDs or source lines for {split}")
    return list(zip(ids, src))


def gold(split, corpus):
    """Only used for evaluation. Verify original CRLF checksums before scoring."""
    spec = json.loads((DATA / "manifest.json").read_bytes())["original_files"][split]
    folder = corpus / split
    folder.mkdir(parents=True, exist_ok=True)
    for extension, side in (("cn", "source"), ("vi", "reference")):
        lines = handoff(f"{split}.{extension}")
        raw = ("\r\n".join(lines) + "\r\n").encode()
        if sha256(raw).hexdigest() != spec[side]["sha256"] or len(lines) != 510:
            raise ValueError(f"Cannot verify original file for {split} {side}")
        (folder / Path(spec[side]["name"]).name).write_bytes(raw)
    return lines
