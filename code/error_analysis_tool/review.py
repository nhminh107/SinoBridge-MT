"""Validation, alignment and local persistence for translation reviews."""

import csv
import hashlib
import io
import json
import sqlite3
from pathlib import Path

FIELDS = ("sample_id", "source", "reference", "prediction", "experiment_id", "model_name", "checkpoint")
LABELS = ("CORRECT", "MISTRANSLATION", "OMISSION", "UNSUPPORTED_ADDITION",
          "ENTITY_ERROR", "NUMBER_OR_TIME_ERROR", "OTHER")


def read_predictions(content):
    rows = {}
    for line_no, line in enumerate(content.decode("utf-8-sig").splitlines(), 1):
        if not line.strip():
            continue
        try:
            item = json.loads(line)
        except ValueError as exc:
            raise ValueError(f"Dòng {line_no} có JSON không hợp lệ.") from exc
        for field in FIELDS:
            if not isinstance(item, dict) or not isinstance(item.get(field), str):
                raise ValueError(f"Dòng {line_no} cần trường văn bản {field}.")
            if field != "prediction" and not item[field].strip():
                raise ValueError(f"Dòng {line_no} có trường {field} rỗng.")
        sample = item["sample_id"]
        if sample in rows:
            raise ValueError(f"Trùng sample_id {sample}.")
        rows[sample] = {field: item[field] for field in FIELDS}
    if not rows:
        raise ValueError("Tệp predictions rỗng.")
    if len({(r["experiment_id"], r["model_name"], r["checkpoint"]) for r in rows.values()}) != 1:
        raise ValueError("Mỗi tệp phải thuộc cùng một experiment, model và checkpoint.")
    return rows


def align(files):
    systems = {}
    for name, content in files:
        try:
            rows = read_predictions(content)
        except ValueError as exc:
            raise ValueError(f"{name} — {exc}") from exc
        experiment = next(iter(rows.values()))["experiment_id"]
        if experiment in systems:
            raise ValueError(f"Trùng experiment_id {experiment} giữa các tệp.")
        if systems:
            first = next(iter(systems.values()))
            if rows.keys() != first.keys():
                mismatch = sorted(rows.keys() ^ first.keys())
                raise ValueError(f"{name} lệch danh sách sample_id, ví dụ {mismatch[0]}.")
            for sample, row in rows.items():
                if any(row[k] != first[sample][k] for k in ("source", "reference")):
                    raise ValueError(f"{name} lệch source hoặc reference tại {sample}.")
        systems[experiment] = rows
    return systems


def record_key(row):
    payload = json.dumps([row[k] for k in FIELDS], ensure_ascii=False)
    return hashlib.sha256(payload.encode()).hexdigest()


def open_progress(path):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(path)
    db.execute("""CREATE TABLE IF NOT EXISTS reviews (
        reviewer TEXT, record TEXT, labels TEXT NOT NULL, notes TEXT NOT NULL,
        PRIMARY KEY (reviewer, record))""")
    return db


def save(db, reviewer, row, labels, notes):
    if not reviewer.strip() or not labels or not set(labels) <= set(LABELS):
        raise ValueError("Nhập tên người gán nhãn và chọn ít nhất một nhãn hợp lệ.")
    if "CORRECT" in labels and len(labels) != 1:
        raise ValueError("CORRECT phải đứng một mình.")
    with db:
        db.execute("INSERT OR REPLACE INTO reviews VALUES (?, ?, ?, ?)",
                   (reviewer.strip(), record_key(row), json.dumps(labels), notes))


def reviews_for(db, reviewer):
    return {key: (json.loads(labels), notes) for key, labels, notes in db.execute(
        "SELECT record, labels, notes FROM reviews WHERE reviewer = ?", (reviewer.strip(),))}


def export(rows, fmt):
    if fmt == "jsonl":
        return "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows).encode()
    buf = io.StringIO(newline="")
    writer = csv.DictWriter(buf, fieldnames=(*FIELDS, "labels", "notes", "annotator"))
    writer.writeheader()
    for row in rows:
        writer.writerow(dict(row, labels=";".join(row["labels"])))
    return buf.getvalue().encode("utf-8-sig")
