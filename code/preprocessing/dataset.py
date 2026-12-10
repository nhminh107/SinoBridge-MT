"""Read the fixed SN08 splits and publish versioned exports."""
import argparse
import csv
import hashlib
import json
import os
import re
from pathlib import Path
from tempfile import TemporaryDirectory
import unicodedata

ROOT = Path(__file__).resolve().parents[2]
SPLITS = ("train", "dev", "test")
SIDES = ("source", "reference")
POLICY = "train-nfc-whitespace-dedup-pair-overlap-v1"
REVIEW_POLICY = "reject-new-normalized-side-overlap-with-dev-test"


def sha256(payload):
    return hashlib.sha256(payload).hexdigest()


def write_json(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def write_jsonl(path, rows):
    with path.open("w", encoding="utf-8") as stream:
        for row in rows:
            stream.write(json.dumps(row, ensure_ascii=False) + "\n")


def normalize(text):
    return " ".join(unicodedata.normalize("NFC", text).split())


def pair_key(row):
    return tuple(normalize(row[side]) for side in SIDES)


def load_corpus(dataset_root=None, splits=SPLITS):
    config = json.loads((ROOT / "configs/data.json").read_text(encoding="utf-8"))
    dataset_root = dataset_root or os.getenv("SN08_DATASET_ROOT")
    rows, files = {}, {}
    for split in splits:
        settings = config["splits"][split]
        columns, files[split] = [], {}
        for side in SIDES:
            original = Path(settings[side])
            path = (
                Path(dataset_root).expanduser() / split / original.name
                if dataset_root else ROOT / original
            )
            try:
                payload = path.read_bytes()
            except FileNotFoundError as error:
                raise ValueError(
                    f"Missing {path}. Set SN08_DATASET_ROOT to the zh-vi directory."
                ) from error
            lines = payload.decode(config["encoding"]).split("\n")
            if lines[-1] == "":
                lines.pop()
            columns.append([line.removesuffix("\r") for line in lines])
            files[split][side] = {"name": path.name, "sha256": sha256(payload), "lines": len(lines)}
        counts = tuple(map(len, columns))
        expected = settings["expected_pairs"]
        if counts != (expected, expected):
            raise ValueError(f"{split}: found {counts} lines, expected {expected} on both sides")
        rows[split] = [
            {"sample_id": f"{split}_{index:06d}", "source": source, "reference": reference}
            for index, (source, reference) in enumerate(zip(*columns, strict=True), start=1)
        ]
    return rows, files


def prepare_train(rows, decisions):
    held_out_pairs = {split: {pair_key(row) for row in rows[split]} for split in ("dev", "test")}
    held_out = held_out_pairs["dev"] | held_out_pairs["test"]
    held_out_sides = {
        side: {split: {pair[index] for pair in pairs} for split, pairs in held_out_pairs.items()}
        for index, side in enumerate(SIDES)
    }
    seen, cleaned, changes = {}, [], []
    for original in rows["train"]:
        sample_id = original["sample_id"]
        decision = decisions.get(sample_id, {})
        status = decision.get("status")
        row = original.copy()
        if status == "FIX":
            for side in SIDES:
                replacement = decision.get(side)
                if not replacement:
                    continue
                normalized = normalize(replacement)
                if normalized != normalize(original[side]):
                    for split, values in held_out_sides[side].items():
                        if normalized in values:
                            raise ValueError(f"Review FIX for {sample_id}: {side} overlaps with {split}")
                row[side] = replacement
        key = pair_key(row)
        action = None
        if status == "REMOVE":
            action = "review_remove"
        elif not all(key):
            action = "empty_side"
        elif key in held_out:
            action = "held_out_pair_overlap"
        elif key in seen:
            action = "duplicate_pair"
        if action:
            change = {"sample_id": sample_id, "action": action}
            if action == "duplicate_pair":
                change["retained_sample_id"] = seen[key]
            changes.append(change)
            continue
        seen[key] = sample_id
        cleaned.append({"sample_id": sample_id, **dict(zip(SIDES, key, strict=True))})
        if key != tuple(original[side] for side in SIDES):
            changes.append({"sample_id": sample_id, "action": "review_fix" if status == "FIX" else "normalize"})
    return cleaned, changes


def load_decisions(path, rows):
    if path is None:
        return {}, None
    payload = Path(path).read_bytes()
    train_ids = {row["sample_id"] for row in rows["train"]}
    decisions = {}
    reader = csv.DictReader(payload.decode("utf-8-sig").splitlines(keepends=True))
    required = {"sample_id", "status", "notes"}
    if not required.issubset(reader.fieldnames or ()):
        raise ValueError("Review CSV requires sample_id, status and notes")
    for line, decision in enumerate(reader, start=2):
        sample_id = decision["sample_id"]
        status = decision["status"]
        replacements = [decision.get(side) or "" for side in SIDES]
        if (
            None in decision or None in decision.values()
            or sample_id not in train_ids or sample_id in decisions
            or status not in {"KEEP", "FIX", "REMOVE", "UNCERTAIN"}
            or not (decision["notes"] or "").strip()
            or (status == "FIX" and not any(map(normalize, replacements)))
            or (status != "FIX" and any(replacements))
            or any(not normalize(text) or text.splitlines() != [text] for text in replacements if text)
        ):
            raise ValueError(f"Invalid train review decision at line {line}")
        decisions[sample_id] = decision
    return decisions, sha256(payload)


def export_corpus(rows, files, version, review=None):
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]*", version):
        raise ValueError("Use a version starting with a letter or digit, e.g. v1")
    decisions, review_sha256 = load_decisions(review, rows)
    train, changes = prepare_train(rows, decisions)
    output = ROOT / "artifacts/processed/shared" / version
    output.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=output.parent) as temporary:
        staging = Path(temporary) / "release"
        staging.mkdir()
        for split, records in {**rows, "train": train}.items():
            write_jsonl(staging / f"{split}.jsonl", records)
            for side, suffix in zip(SIDES, ("cn", "vi"), strict=True):
                text = "".join(row[side] + "\n" for row in records)
                (staging / f"{split}.{suffix}").write_text(text, encoding="utf-8")
            ids = "".join(row["sample_id"] + "\n" for row in records)
            (staging / f"{split}.ids").write_text(ids, encoding="utf-8")
        write_jsonl(staging / "train_changes.jsonl", changes)
        manifest = {
            "version": version,
            "policy": POLICY,
            "original_files": files,
            "review_sha256": review_sha256,
            "review_decisions": {status: sum(d["status"] == status for d in decisions.values())
                                 for status in ("KEEP", "FIX", "REMOVE", "UNCERTAIN")},
            "processed_counts": {**{split: len(records) for split, records in rows.items()}, "train": len(train)},
            "train_change_counts": {action: sum(c["action"] == action for c in changes)
                                    for action in sorted({c["action"] for c in changes})},
            "files": {path.name: sha256(path.read_bytes()) for path in sorted(staging.iterdir())},
        }
        if review_sha256 is not None:
            manifest["review_policy"] = REVIEW_POLICY
        write_json(staging / "manifest.json", manifest)
        try:
            staging.rename(output)
        except OSError:
            existing = output / "manifest.json"
            if not (
                existing.is_file() and existing.read_bytes() == (staging / "manifest.json").read_bytes()
                and all((output / name).is_file() and sha256((output / name).read_bytes()) == digest
                        for name, digest in manifest["files"].items())
            ):
                raise ValueError(f"Version {version} already exists with different or incomplete contents")
    return output, manifest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset-root", type=Path)
    parser.add_argument("--version", required=True)
    parser.add_argument("--review", type=Path)
    args = parser.parse_args()
    output, manifest = export_corpus(*load_corpus(args.dataset_root), args.version, args.review)
    print(output)
    print(manifest["processed_counts"], manifest["train_change_counts"])


if __name__ == "__main__":
    main()
