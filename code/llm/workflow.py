"""SN08 E2 configuration, private data download and isolated GPU stages."""
import json
import os
from pathlib import Path
import subprocess
import sys

import yaml

from llm.data import read_split

ROOT = Path(__file__).resolve().parents[2]


def config(name):
    return yaml.safe_load((ROOT / "configs" / name).read_text(encoding="utf-8"))


def finetune(smoke=False):
    cfg = config("E2.yaml")
    if smoke:
        cfg["run_id"] = "e2_smoke_01"
        cfg["training"]["epochs"] = 1
    return cfg


def benchmarks():
    base = finetune()
    shared = {key: base[key] for key in ("experiment_id", "seed", "prompt", "dataset", "decoding")}
    return {
        name: dict(shared, splits={"test": "test.cn"}, run_id=name,
                   model=model["model"], revision=model["revision"])
        for name, model in config("E2_zero_shot.yaml")["runs"].items()
    }


def download(cfg, files):
    from huggingface_hub import snapshot_download

    dataset = cfg["dataset"]
    token = True  # locally cached login or HF_TOKEN
    if Path("/kaggle/working").is_dir():
        from kaggle_secrets import UserSecretsClient
        token = UserSecretsClient().get_secret("HF_TOKEN")
    snapshot_download(dataset["repo"], repo_type="dataset", revision=dataset["revision"],
                      local_dir=ROOT / "data/sn08-data" / dataset["revision"], token=token,
                      allow_patterns=[f"processed/{dataset['version']}/{name}"
                                      for name in ["manifest.json", *files]])


def launch(stage, cfg, output):
    # Release all training allocations before loading the adapter for generation.
    env = dict(os.environ, HF_HUB_DISABLE_IMPLICIT_TOKEN="1")
    env["CUDA_VISIBLE_DEVICES"] = env.get("CUDA_VISIBLE_DEVICES", "0").split(",")[0]
    subprocess.run([sys.executable, "-u", "-m", "llm.workflow", stage, cfg["run_id"],
                    str(output.resolve())], env=env, cwd=ROOT / "code", check=True)


def worker(stage, name, output):
    smoke = name == finetune(True)["run_id"]
    cfg = benchmarks()[name] if stage == "zero" else finetune(smoke)
    if name != cfg["run_id"]:
        raise ValueError("Unknown run")
    if stage == "train":
        from llm.experiment import train
        train_rows, dev_rows = (read_split(ROOT, cfg, split) for split in ("train", "dev"))
        if smoke:
            train_rows, dev_rows = train_rows[:32], dev_rows[:8]
        print("Train/dev", len(train_rows), len(dev_rows))
        print(train(cfg, train_rows, dev_rows, output))
        return
    split = "dev" if smoke else "test"
    rows = read_split(ROOT, cfg, split)
    if smoke:
        rows = rows[:8]
    raw = output / "raw" / cfg["experiment_id"] / name / f"{split}.jsonl"
    if raw.exists():
        raise FileExistsError(raw)
    if stage == "zero":
        from llm.benchmark import generate
        generate(cfg, rows, output, raw, config("E2_zero_shot.yaml"))
    elif stage == "predict":
        from llm.experiment import predict
        predict(cfg, rows, output, split=split, target=raw)
    else:
        raise ValueError(stage)
    records = [json.loads(line) for line in raw.read_bytes().splitlines()]
    if [r["sample_id"] for r in records] != [r["sample_id"] for r in rows]:
        raise ValueError("Prediction IDs do not match input")
    print(name, len(records), "predictions, blank", sum(not r["prediction"] for r in records))


if __name__ == "__main__":
    worker(sys.argv[1], sys.argv[2], Path(sys.argv[3]))
