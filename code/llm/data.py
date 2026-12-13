"""Read the SN08 handoff or a legacy CSV and construct Qwen translation examples."""

import csv
import hashlib
import json
from pathlib import Path


def read_handoff(root, config, split):
    dataset = config["dataset"]
    base = root / "data/sn08-data" / dataset["revision"] / "processed" / dataset["version"]
    manifest = json.loads((base / "manifest.json").read_text(encoding="utf-8"))

    def lines(name):
        content = (base / name).read_bytes()
        if hashlib.sha256(content).hexdigest() != manifest["files"][name]:
            raise ValueError(f"Checksum không khớp manifest: {name}")
        # Split on file newlines only; retain Unicode line separators inside text.
        return content.decode("utf-8-sig").rstrip("\n").split("\n")

    source = lines(config["splits"][split])
    if split == "test":
        ids = lines("test.ids")
        rows = [dict(sample_id=i.rstrip("\r"), source=s.rstrip("\r"))
                for i, s in zip(ids, source, strict=True)]
        fields = ("sample_id", "source")
    else:
        fields = ("sample_id", "source", "reference")
        rows = [{k: obj[k] for k in fields} for obj in map(json.loads, source)]
    if len(rows) != manifest["processed_counts"][split]:
        raise ValueError(f"{split}: số dòng khác manifest.")
    if any(not isinstance(r[k], str) or not r[k].strip() for r in rows for k in fields):
        raise ValueError(f"{split}: phát hiện giá trị rỗng hoặc sai kiểu.")
    if len({r["sample_id"] for r in rows}) != len(rows):
        raise ValueError(f"{split}: trùng sample_id.")
    return rows


def read_split(root, config, split):
    if "dataset" in config and isinstance(config["dataset"], dict):
        return read_handoff(root, config, split)
    path = root / config["splits"][split]
    if not path.is_file():
        raise FileNotFoundError(f"Thiếu {path}. Điền đường dẫn CSV từ issue #3 trong configs/E2.yaml.")
    spec = json.loads((root / "configs/data.json").read_text(encoding="utf-8"))["splits"][split]
    rows = []
    seen = set()
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        fields = set(reader.fieldnames or ())
        if not {"cn", "vi"} <= fields:
            raise ValueError(f"{path}: cần cột cn và vi.")
        # Only the original, unfiltered split can safely derive IDs from its position.
        if "sample_id" not in fields and path.resolve() != (root / spec["csv"]).resolve():
            raise ValueError(f"{path}: CSV đã xử lý phải giữ cột sample_id từ dòng gốc.")
        for index, row in enumerate(reader, 1):
            sample = row.get("sample_id", f"{split}_{index:06d}")
            if not sample or not sample.strip() or sample in seen or not all(
                (row[k] or "").strip() for k in ("cn", "vi")
            ):
                raise ValueError(f"{path}: ID trùng hoặc dữ liệu rỗng tại bản ghi {index}.")
            seen.add(sample)
            rows.append(dict(sample_id=sample, source=row["cn"], reference=row["vi"]))
    if not rows or ((split != "train" or "sample_id" not in fields) and len(rows) != spec["expected_pairs"]):
        raise ValueError(f"{path}: số cặp không phù hợp với split {split} ({len(rows)}).")
    return rows


def prompt_ids(tokenizer, instruction, source):
    return tokenizer.apply_chat_template(
        [{"role": "user", "content": f"{instruction}\n{source}"}],
        tokenize=True, add_generation_prompt=True, enable_thinking=False,
    )


def encode_pair(tokenizer, config, row):
    prompt = prompt_ids(tokenizer, config["prompt"], row["source"])
    answer = tokenizer.encode(row["reference"], add_special_tokens=False) + [tokenizer.eos_token_id]
    tokens = prompt + answer
    if len(tokens) > config["training"]["max_length"]:
        raise ValueError(f'{row["sample_id"]}: cần {len(tokens)} token. Kiểm tra max_length trước khi train.')
    return {"input_ids": tokens, "attention_mask": [1] * len(tokens),
            "labels": [-100] * len(prompt) + answer}
