"""Loopback-only HTTP server for the SinoBridge annotation workspace."""

import argparse
from contextlib import closing
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import random

from review import FIELDS, LABELS, align, export, open_progress, record_key, reviews_for, save

HERE = Path(__file__).resolve().parent
PROGRESS = HERE.parents[1] / "error_analysis/annotations/progress.sqlite3"
ASSETS = {"/": ("index.html", "text/html"), "/styles.css": ("styles.css", "text/css"),
          "/app.js": ("app.js", "text/javascript"), "/landscape.js": ("landscape.js", "text/javascript")}


def demo_files():
    sentences = [
        ("demo_01", "春雨至", "Mưa xuân đến.", "Mưa xuân đến.", "Mưa đến."),
        ("demo_02", "二舟渡河", "Hai thuyền qua sông.", "Ba thuyền qua sông.", "Hai thuyền qua sông."),
    ]
    files = []
    for index, experiment in enumerate(("e1_fairseq", "e2_llm"), 3):
        rows = [dict(sample_id=s[0], source=s[1], reference=s[2], prediction=s[index],
                     experiment_id=experiment, model_name="demo", checkpoint="demo")
                for s in sentences]
        files.append((experiment, export(rows, "jsonl")))
    return files


def open_dataset(data):
    files = [(f["name"], f["text"].encode()) for f in data.get("files", [])] or demo_files()
    systems = align(files)
    ids = sorted(next(iter(systems.values())))
    total = len(ids)
    if total >= 100 and data.get("sample100", True):
        ids = random.Random(int(data.get("seed", 42))).sample(ids, 100)
    samples = []
    for sample in ids:
        rows = [dict(r[sample], key=record_key(r[sample])) for r in systems.values()]
        samples.append({"id": sample, "rows": rows})
    return {"samples": samples, "total": total, "labels": LABELS}


def fields(row):
    record = {k: row[k] for k in FIELDS}
    if not all(isinstance(v, str) for v in record.values()):
        raise ValueError("Các trường prediction phải là văn bản.")
    return record


def api(path, data, db_path):
    if path == "/api/open":
        return open_dataset(data)
    reviewer = data["reviewer"].strip()
    with closing(open_progress(db_path)) as db:
        if path == "/api/save":
            labels, notes = data["labels"], data["notes"]
            if not isinstance(labels, list) or not isinstance(notes, str):
                raise ValueError("Nhãn hoặc ghi chú không hợp lệ.")
            save(db, reviewer, fields(data["row"]), labels, notes)
            return {"ok": True}
        saved = reviews_for(db, reviewer)
        if path == "/api/reviews":
            return saved
        if path == "/api/export":
            fmt = data["format"]
            if fmt not in ("csv", "jsonl"):
                raise ValueError("Chọn CSV hoặc JSONL.")
            annotated = []
            for item in data["rows"]:
                row = fields(item)
                key = record_key(row)
                if key in saved:
                    labels, notes = saved[key]
                    annotated.append(dict(row, labels=labels, notes=notes, annotator=reviewer))
            return {"text": export(annotated, fmt).decode("utf-8")}
    raise ValueError("Thao tác không hợp lệ.")


class Handler(BaseHTTPRequestHandler):
    def send_content(self, code, content, mime):
        self.send_response(code)
        self.send_header("Content-Type", mime + "; charset=utf-8")
        self.send_header("Content-Length", str(len(content)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Content-Security-Policy", "default-src 'self'; style-src 'self'; img-src 'self' data:; frame-ancestors 'none'")
        self.end_headers()
        self.wfile.write(content)

    def do_GET(self):
        asset = ASSETS.get(self.path.split("?", 1)[0])
        if not asset:
            return self.send_error(404)
        name, mime = asset
        self.send_content(200, (HERE / "web" / name).read_bytes(), mime)

    def do_POST(self):
        host = self.headers.get("Host", "")
        if host not in {f"127.0.0.1:{self.server.server_port}", f"localhost:{self.server.server_port}"}:
            return self.send_error(403)
        if self.headers.get("Origin", "http://" + host) != "http://" + host:
            return self.send_error(403)
        if self.headers.get_content_type() != "application/json":
            return self.send_error(415)
        try:
            size = int(self.headers.get("Content-Length", 0))
            if not 0 < size <= 64 * 1024 * 1024:
                return self.send_error(413)
            data = json.loads(self.rfile.read(size))
            result = api(self.path, data, self.server.db_path)
            code = 200
        except (ValueError, KeyError, TypeError, AttributeError) as exc:
            result, code = {"error": str(exc)}, 400
        self.send_content(code, json.dumps(result, ensure_ascii=False).encode(), "application/json")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=8512)
    args = parser.parse_args()
    with ThreadingHTTPServer(("127.0.0.1", args.port), Handler) as server:
        server.db_path = PROGRESS
        print(f"SinoBridge: http://127.0.0.1:{server.server_port}", flush=True)
        server.serve_forever()
