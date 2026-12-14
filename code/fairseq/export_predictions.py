"""Xuất lại test JSONL của các baseline E1 từ bản dịch .vi đã lưu."""
import argparse
import json
from pathlib import Path
import sys

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "preprocessing"))
from dataset import ROOT, load_corpus, sha256

RUNS = ("baseline1", "baseline2", "baseline3")


def export_run(run_id, gold, originals, output_dir):
    config = ROOT / "configs/e1_fairseq" / f"{run_id}.yaml"
    run = yaml.safe_load(config.read_text(encoding="utf-8"))
    metrics = ROOT / run["evaluation"]["metrics_path"]
    if originals != json.loads(metrics.read_text(encoding="utf-8"))["original_files"]:
        raise ValueError(f"Test gốc không khớp với {metrics}.")
    decoding = run["decoding"]
    source = ROOT / decoding["local_predictions_path"]
    payload = source.read_bytes()
    # Only LF separates records. Empty translations and Unicode separators are data.
    predictions = payload.decode("utf-8").removesuffix("\n").split("\n")
    if len(predictions) != len(gold):
        raise ValueError(f"{source}: cần {len(gold)} bản dịch, nhận {len(predictions)}.")
    if sha256(payload) != decoding["local_predictions_sha256"]:
        raise ValueError(f"{source}: SHA-256 không khớp {config}.")

    experiment = run["experiment_id"]
    link = ROOT / "checkpoint" / experiment / f"{run_id}.txt"
    metadata = dict(
        experiment_id=experiment,
        model_name=run["training"]["architecture_in_notebook"],
        checkpoint=link.read_text(encoding="utf-8").strip(),
        run_id=run_id,
        checkpoint_path=decoding["notebook_configuration"]["checkpoint_path_in_kaggle"],
    )
    rows = [dict(row, prediction=text, **metadata)
            for row, text in zip(gold, predictions, strict=True)]
    target = output_dir / experiment / run_id / "test.jsonl"
    target.parent.mkdir(parents=True, exist_ok=True)
    data = "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows).encode()
    if not target.exists():
        with target.open("xb") as stream:
            stream.write(data)
    elif target.read_bytes() != data:
        raise ValueError(f"{target} đã có nội dung khác. Chọn --output-dir mới.")
    print(f"{run_id}: {len(rows)} câu → {target}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run-id", choices=RUNS, help="Mặc định xuất cả ba baseline.")
    parser.add_argument("--dataset-root", type=Path, help="Thư mục zh-vi chứa test/.")
    parser.add_argument("--output-dir", type=Path, default=ROOT / "predictions")
    args = parser.parse_args()
    try:
        corpus, originals = load_corpus(args.dataset_root, ("test",))
        for run_id in ([args.run_id] if args.run_id else RUNS):
            export_run(run_id, corpus["test"], originals["test"], args.output_dir)
    except (OSError, ValueError) as error:
        parser.exit(1, f"{error}\n")


if __name__ == "__main__":
    main()
