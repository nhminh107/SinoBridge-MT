"""Build a private Kaggle notebook from the E3 sources. No corpus or tokens embedded."""
import json
from pathlib import Path

from common import BASE, CONFIG, HERE, ROOT

FILES = [
    HERE / name for name in ("common.py", "generate.py", "rerank.py", "evaluate_e3.py",
                              "test_rerank.py", "config.json", "requirements.txt")
] + [
    ROOT / name for name in ("code/preprocessing/dataset.py", "code/evaluation/evaluate.py",
                              "configs/data.json", "metrics/e1_fairseq/baseline3/test.json")
]


def build(destination):
    sources = {p.relative_to(ROOT).as_posix(): p.read_text(encoding="utf8") for p in FILES}
    cells = []

    def cell(body, markdown=False):
        record = {"id": f"e3-{len(cells)}", "cell_type": "markdown" if markdown else "code",
                  "source": body.strip().splitlines(keepends=True), "metadata": {}}
        if not markdown:
            compile(body.strip(), record["id"], "exec")
            record.update(execution_count=None, outputs=[])
        cells.append(record)

    cell("""
# E3 · Hải · Fairseq + Knowledge_v2
Chạy trong Kaggle **Private**, GPU T4, Internet bật. Gắn secret HF_TOKEN có quyền đọc SN08.
Notebook dùng checkpoint Baseline 3. Không huấn luyện lại. Giữ Output riêng tư.
Nếu Drive giới hạn tải, thêm bốn tệp gốc vào một Kaggle Input riêng tư trước khi chạy.
""", True)
    cell("""
from pathlib import Path
import os, subprocess, sys, tempfile, json, hashlib, shutil
root = Path(tempfile.mkdtemp(prefix="sn08-e3-", dir="/tmp"))
code = root / "code/E3/Baseline_2"
""" + f"sources = {sources!r}\n" + """
for name, content in sources.items():
    path = root / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")
settings = json.loads((code / "config.json").read_bytes())
base = root / "artifacts/processed/e3_knowledge_v2/hai"
inputs = base / "inputs"
inputs.mkdir(parents=True)
output = Path("/kaggle/working/E3_Baseline_2")
def run(*cmd):
    subprocess.run([str(s) for s in cmd], check=True, cwd=code)
run(sys.executable, "-m", "pip", "install", "-q", "uv", "gdown")
""")
    cell("## 1. Chuẩn bị môi trường riêng cho Fairseq và kiểm thử thuật toán", True)
    cell("""
run(sys.executable, "-m", "uv", "venv", "--python", "3.10", "--seed", root / "venv")
py = root / "venv/bin/python"
run(py, "-m", "pip", "install", "-q", "pip==24.0")
run(py, "-m", "pip", "install", "-q", "torch==2.11.0", "--index-url", "https://download.pytorch.org/whl/cu130")
run(py, "-m", "pip", "install", "-q", "-r", "requirements.txt")
run(py, "-m", "pip", "install", "-q", "--no-deps", "fairseq==0.12.2")
run(py, "-m", "unittest", "test_rerank")
""")
    cell("## 2. Lấy đầu vào từ Drive và đúng revision v1 của nhóm", True)
    cell("""
import gdown
from huggingface_hub import snapshot_download
from kaggle_secrets import UserSecretsClient

files = {
    "dict.shared.txt": ("1nVRjSAtQ8w1ALegu_JvlBnIB2jvklzNz", 131978),
    "spm.model": ("1Ub6nBbrPQH3NCCdQ_zEx7kbSfdiiHNCf", 468244),
    "knowledge.json": ("1PgfWiC2E2H8ex7n0FGZYSinqXEojX9Mw", 100780203),
    "checkpoint_best.pt": ("1TOV7AvER9sgU6EfAJwKXazxjArFi2v30", 605441427),
}
for name, (file_id, size) in files.items():
    path = inputs / name
    if not path.exists():
        candidates = [p for p in Path("/kaggle/input").rglob(name) if p.stat().st_size == size]
        if len(candidates) == 1:
            shutil.copyfile(candidates[0], path)
        else:
            gdown.download(id=file_id, output=str(path), quiet=False)
    if not path.is_file() or path.stat().st_size != size:
        raise ValueError("Kiểm tra bản gốc trên Drive và tạo lại thư mục tạm cho " + name)
def snapshot(names):
    rev = settings["dataset_revision"]
    snapshot_download("SinoBridge/sn08-data", repo_type="dataset", revision=rev,
                      local_dir=root / "data/sn08-data" / rev,
                      allow_patterns=["processed/v1/" + name for name in names],
                      token=UserSecretsClient().get_secret("HF_TOKEN"))
snapshot(["manifest.json", "train.jsonl", "dev.ids", "dev.cn", "test.ids", "test.cn"])
""")
    cell("## 3. Tạo 5 ứng viên từ câu nguồn trên dev và test", True)
    cell("""
run(py, "generate.py")
""")
    cell("## 4. Chọn λ trên dev, khóa cấu hình, sau đó đánh giá trên test", True)
    cell("""
snapshot(["dev.vi", "test.vi"])
run(py, "evaluate_e3.py", "--output", output)
print((output / "metrics/comparison.csv").read_text())
""")
    notebook = {"nbformat": 4, "nbformat_minor": 5, "cells": cells,
                "metadata": {"kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"}}}
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(json.dumps(notebook, ensure_ascii=False, indent=1), encoding="utf-8")
    print(destination)


if __name__ == "__main__":
    build(BASE / "E3_Baseline_2.ipynb")
