"""Read the private CSV handoff and construct Qwen translation examples."""

import csv
import json
from pathlib import Path


def read_split(root, config, split):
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
