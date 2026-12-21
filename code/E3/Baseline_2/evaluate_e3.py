"""Fit on train, select on dev and evaluate the fixed decision on the SN08 test."""
import argparse
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

from common import BASE, CONFIG, DATA, HERE, INPUTS, ROOT, digest, gold, handoff, save, sources
from rerank import choose, features, fit

sys.path.insert(0, str(ROOT / "code"))
from evaluation.evaluate import compare, evaluate


def build(output):
    knowledge = INPUTS / "knowledge.json"
    train = list(map(json.loads, handoff("train.jsonl")))
    if len(train) != 17622 or len({row["sample_id"] for row in train}) != len(train):
        raise ValueError("Expected the original processed train v1")
    cues = fit(json.loads(knowledge.read_bytes()), train, CONFIG["knowledge"])
    if not cues:
        raise ValueError("No usable cues, check the Knowledge resource")
    save(output / "cues.json", cues)
    report = {"knowledge_sha256": digest(knowledge), "train_sha256": digest(DATA / "train.jsonl"),
              "train_count": len(train), "cues_sha256": digest(output / "cues.json"),
              "single": sum(len(k) == 1 for k in cues), "pair": sum(len(k) == 2 for k in cues)}
    save(output / "fit.json", report)
    print(report, flush=True)
    return cues


def prepare(split, candidates, cues):
    rows = json.loads((candidates / f"{split}.json").read_bytes())
    prepared = []
    for (sample, source), row in zip(sources(split), rows, strict=True):
        if (set(row) != {"sample_id", "source", "hypotheses"} or
                row["sample_id"] != sample or row["source"] != source):
            raise ValueError(f"Unexpected candidate ID, source or fields for {sample}")
        hypotheses = row["hypotheses"]
        if len(hypotheses) != CONFIG["decoding"]["beam"]:
            raise ValueError(f"Wrong n-best size for {sample}")
        if any(h["score"] < nxt["score"] for h, nxt in zip(hypotheses, hypotheses[1:])):
            raise ValueError(f"Unsorted hypotheses for {sample}")
        scores, count = features(source, hypotheses, cues)
        prepared.append((sample, source, hypotheses, scores, count))
    return prepared


def select(rows, strength):
    predictions, changed = [], 0
    for sample, source, hypotheses, scores, _ in rows:
        index = choose(hypotheses, scores, strength)
        text = hypotheses[index]["text"]
        changed += text != hypotheses[0]["text"]
        predictions.append(dict(sample_id=sample, source=source, prediction=text))
    return predictions, changed


def measure(output, corpus, split, refs, selected, run_id, strength, baseline=False):
    predictions, changed = selected
    experiment = "e1_fairseq" if baseline else CONFIG["experiment_id"]
    relpath = Path("predictions") / experiment / run_id / f"{split}.jsonl"
    target = output / relpath
    target.parent.mkdir(parents=True, exist_ok=True)
    with target.open("w", encoding="utf-8", newline="\n") as stream:
        for item, ref in zip(predictions, refs, strict=True):
            row = dict(item, reference=ref, experiment_id=experiment, run_id=run_id,
                       model_name=CONFIG["baseline_model"], checkpoint=CONFIG["baseline_checkpoint"])
            stream.write(json.dumps(row, ensure_ascii=False) + "\n")
    path, result = evaluate(target, experiment, run_id, split, corpus, output / "metrics")
    result["predictions"]["path"] = relpath.as_posix()
    result.update(paths_relative_to="project_root", reranking_lambda=strength, changed=changed)
    save(path, result)
    return path, dict(result["scores"], strength=strength, changed=changed)


def best(results):
    return max(results, key=lambda r: (r["sacrebleu"], r["chrfpp"], -r["strength"]))


def run(output, candidates, fit_only=False):
    if output.resolve() == ROOT.resolve():
        raise ValueError("Use a private output folder, separate from the repository root")
    if (output / "selection.json").exists() or (output / "metrics").exists():
        raise FileExistsError("Use a fresh output directory to preserve previous results")
    cues = build(output)
    if fit_only:
        return
    generation = json.loads((candidates / "run.json").read_bytes())
    if generation["decoding"] != CONFIG["decoding"]:
        raise ValueError("Decoding configuration differs")
    for name in ("checkpoint_best.pt", "dict.shared.txt", "spm.model"):
        if digest(INPUTS / name) != generation["inputs"][name]:
            raise ValueError(f"Mismatch in {name}")
    run_id = CONFIG["run_id"]
    with TemporaryDirectory() as tmp:
        corpus = Path(tmp)
        dev = prepare("dev", candidates, cues)
        dev_refs = gold("dev", corpus)
        trials = []
        for i, strength in enumerate(CONFIG["lambdas"]):
            _, trial = measure(output, corpus, "dev", dev_refs, select(dev, strength),
                               f"{run_id}_dev_{i}", strength)
            trials.append(trial)
            print("dev", trial, flush=True)
        chosen = best(trials)["strength"]
        positive = best([t for t in trials if t["strength"] > 0])["strength"]
        save(output / "selection.json", {
            "config": CONFIG, "generation": generation, "fit": json.loads((output / "fit.json").read_bytes()),
            "dev": trials, "selected": chosen, "best_positive": positive,
            "versions": json.loads((output / "metrics" / CONFIG["experiment_id"] /
                                     f"{run_id}_dev_0/dev.json").read_bytes())["protocol"],
            "candidate_checksums": {s: digest(candidates / f"{s}.json") for s in ["dev", "test"]},
            "source_checksums": {p.name: digest(p) for p in HERE.glob("*.py")},
        })
        test = prepare("test", candidates, cues)
        plans = [("baseline3_replay", 0, True), (run_id, chosen, False)]
        if chosen == 0:
            plans.append((run_id + "_positive", positive, False))
        decisions = [(name, strength, base, select(test, strength)) for name, strength, base in plans]
        refs = gold("test", corpus)
        official = ROOT / "metrics/e1_fairseq/baseline3/test.json"
        paths = [official]
        summary = {"covered": sum(count > 0 for *_, count in test), "scores": {}}
        for name, strength, base, decision in decisions:
            path, scores = measure(output, corpus, "test", refs, decision, name, strength, base)
            paths.append(path)
            summary["scores"][name] = scores
        compare(paths, output / "metrics/comparison.csv")
        save(output / "summary.json", summary)
        print(summary)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fit-only", action="store_true")
    parser.add_argument("--candidates", type=Path, default=BASE / "candidates")
    parser.add_argument("--output", type=Path, default=BASE / CONFIG["run_id"])
    args = parser.parse_args()
    run(args.output, args.candidates, args.fit_only)
