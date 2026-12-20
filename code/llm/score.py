"""Join references only after generation, then use the team's evaluator."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from evaluation.evaluate import evaluate, load_corpus, validate_predictions, write_json
from llm.data import read_split
from llm.workflow import ROOT, benchmarks, finetune


def restore_test(root, cfg, folder):
    """Recreate original bytes from the LF handoff only if both hashes match."""
    data = cfg["dataset"]
    base = root / "data/sn08-data" / data["revision"] / "processed" / data["version"]
    manifest = json.loads((base / "manifest.json").read_bytes())
    originals = manifest["original_files"]["test"]
    settings = json.loads((ROOT / "configs/data.json").read_bytes())["splits"]["test"]
    (folder / "test").mkdir()
    for side, name in (("source", "test.cn"), ("reference", "test.vi")):
        payload = (base / name).read_bytes()
        if sha256(payload).hexdigest() != manifest["files"][name]:
            raise ValueError(f"Bad handoff checksum for {name}")
        original = originals[side]
        if sha256(payload).hexdigest() != original["sha256"]:
            payload = payload.replace(b"\r\n", b"\n").replace(b"\n", b"\r\n")
        if sha256(payload).hexdigest() != original["sha256"]:
            raise ValueError(f"Cannot reconstruct original {side}")
        (folder / "test" / Path(settings[side]).name).write_bytes(payload)
    rows, files = load_corpus(folder, ("test",))
    if files["test"] != originals:
        raise ValueError("Unexpected original test files")
    gold = rows["test"]
    if read_split(root, cfg, "test") != [dict(sample_id=r["sample_id"], source=r["source"]) for r in gold]:
        raise ValueError("Test source or ID order differs from original")
    return gold


def join_predictions(raw, gold, cfg):
    refs = {r["sample_id"]: r["reference"] for r in gold}
    experiment, name = cfg["experiment_id"], cfg["run_id"]
    checkpoint = (f"checkpoint/{experiment}/{name}/adapter" if "training" in cfg
                  else f"{cfg['model']}@{cfg['revision']}")
    expected = dict(model_name=cfg["model"], checkpoint=checkpoint,
                    dataset_version=cfg["dataset"]["version"], dataset_revision=cfg["dataset"]["revision"])
    lines, changed = [], []
    for line in raw.splitlines():
        row = json.loads(line)
        sample = row["sample_id"]
        if "reference" in row or sample not in refs or any(row.get(k) != v for k, v in expected.items()):
            raise ValueError(f"{name}: invalid raw record for {sample}")
        text = row["prediction"]
        if not isinstance(text, str):
            raise ValueError(f"{name}: invalid prediction for {sample}")
        if len(text.splitlines()) > 1:
            row["prediction"] = " ".join(text.splitlines())
            changed.append(sample)
        row["reference"] = refs[sample]
        lines.append(json.dumps(row, ensure_ascii=False) + "\n")
    ordered = validate_predictions("".join(lines).encode(), gold, experiment)
    return "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in ordered).encode(), changed


def score(cfg, raw_path, output, data_root=ROOT):
    run = Path(cfg["experiment_id"]) / cfg["run_id"]
    relative = Path("predictions") / run / "test.jsonl"
    target = output / relative
    raw = raw_path.read_bytes()
    with TemporaryDirectory() as tmp:
        corpus = Path(tmp)
        gold = restore_test(data_root, cfg, corpus)
        payload, changed = join_predictions(raw, gold, cfg)
        if target.resolve() == raw_path.resolve():
            raise ValueError("Raw and scored paths must differ")
        targets = [target]
        if "training" in cfg:
            targets.append(output / "predictions/E2.jsonl")
        for path in targets:
            if path.exists() and path.read_bytes() != payload:
                raise FileExistsError(path)
        target.parent.mkdir(parents=True, exist_ok=True)
        for path in targets:
            path.write_bytes(payload)
        path, result = evaluate(target, cfg["experiment_id"], cfg["run_id"],
                                dataset_root=corpus, metrics_dir=output / "metrics")
        result["predictions"]["path"] = relative.as_posix()
        result["paths_relative_to"] = "project_root"
        result["prediction_export"] = {"raw_sha256": sha256(raw).hexdigest(),
                                       "line_breaks_to_spaces": changed}
        write_json(path, result)
        print(cfg["run_id"], result["scores"])
        return path


if __name__ == "__main__":
    runs = {finetune()["run_id"]: finetune(), **benchmarks()}
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run_id", choices=runs)
    parser.add_argument("raw", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    score(runs[args.run_id], args.raw, args.output)
