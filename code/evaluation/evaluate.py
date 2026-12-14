"""Validate SN08 predictions, compute corpus metrics and compare runs."""
import argparse
import csv
from importlib.metadata import version
import json
from pathlib import Path
import re
import sys
from tempfile import TemporaryDirectory

import sacrebleu
from sacrebleu.metrics import BLEU, CHRF
from sacremoses import MosesTokenizer

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "preprocessing"))
from dataset import ROOT, SIDES, load_corpus, sha256, write_json

FIELDS = ("sample_id", *SIDES, "prediction", "experiment_id", "model_name", "checkpoint")
METADATA = ("experiment_id", "model_name", "checkpoint")
METRICS = ROOT / "metrics"
MOSES_OPTIONS = {"aggressive_dash_splits": False, "escape": False, "return_str": True}
BLEU_OPTIONS = {"tokenize": "none", "lowercase": False, "smooth_method": "exp",
                "effective_order": False, "max_ngram_order": 4}
CHRF_OPTIONS = {"char_order": 6, "word_order": 2, "beta": 2, "lowercase": False,
                "whitespace": False, "eps_smoothing": False}


def check_identifier(value, name):
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]*", value):
        raise ValueError(f"Invalid {name}: use letters, digits, dots, hyphens or underscores")


def validate_predictions(payload, gold, experiment_id):
    expected = {row["sample_id"]: row for row in gold}
    records, seen, errors = {}, set(), []
    metadata = None
    for number, line in enumerate(payload.decode("utf-8").split("\n"), start=1):
        if not line.strip():
            continue
        try:
            row = json.loads(line)
        except json.JSONDecodeError as error:
            errors.append(f"line {number}: invalid JSON ({error.msg})")
            continue
        if not isinstance(row, dict) or any(not isinstance(row.get(field), str) for field in FIELDS):
            errors.append(f"line {number}: expected string fields {', '.join(FIELDS)}")
            continue
        sample_id = row["sample_id"]
        problems = []
        if sample_id in seen:
            problems.append("duplicate ID")
        seen.add(sample_id)
        if sample_id not in expected:
            problems.append("unexpected ID")
        else:
            for side in SIDES:
                if row[side] != expected[sample_id][side]:
                    problems.append(f"{side} differs from original split")
        if row["experiment_id"] != experiment_id:
            problems.append("experiment_id differs from requested experiment")
        if any(not row[field].strip() for field in METADATA):
            problems.append("empty experiment metadata")
        current_metadata = tuple(row[field] for field in METADATA)
        if metadata is None:
            metadata = current_metadata
        elif current_metadata != metadata:
            problems.append("inconsistent model/checkpoint/experiment metadata")
        prediction = row["prediction"]
        if (prediction and prediction.splitlines() != [prediction]) or re.search(r"[\x00-\x08\x0b-\x1f\x7f]", prediction):
            problems.append("prediction must be a single line of text")
        if problems:
            errors.append(f"line {number}, {sample_id}: {', '.join(problems)}")
        else:
            records[sample_id] = row
    missing = expected.keys() - seen
    if missing:
        errors.append(f"{len(missing)} missing IDs: {', '.join(sorted(missing)[:10])}")
    if errors:
        raise ValueError(f"{len(errors)} validation errors:\n" + "\n".join(errors[:20]))
    return [records[row["sample_id"]] for row in gold]


def evaluate(predictions, experiment_id, run_id, split="test", dataset_root=None, metrics_dir=METRICS):
    for value, name in ((experiment_id, "experiment ID"), (run_id, "run ID")):
        check_identifier(value, name)
    if split not in {"dev", "test"}:
        raise ValueError("Evaluation split must be dev or test")
    rows, originals = load_corpus(dataset_root, (split,))
    payload = Path(predictions).read_bytes()
    records = validate_predictions(payload, rows[split], experiment_id)
    hypotheses = [row["prediction"] for row in records]
    references = [row["reference"] for row in records]
    moses = MosesTokenizer(lang="vi")
    bleu = BLEU(**BLEU_OPTIONS)
    chrf = CHRF(**CHRF_OPTIONS)
    bleu_score = bleu.corpus_score(
        [moses.tokenize(text, **MOSES_OPTIONS) for text in hypotheses],
        [[moses.tokenize(text, **MOSES_OPTIONS) for text in references]],
    )
    chrf_score = chrf.corpus_score(hypotheses, [references])
    result = {
        "experiment_id": experiment_id,
        "run_id": run_id,
        "split": split,
        "sample_count": len(records),
        "blank_predictions": sum(not text.strip() for text in hypotheses),
        "model_name": records[0]["model_name"],
        "checkpoint": records[0]["checkpoint"],
        "predictions": {"path": str(predictions), "sha256": sha256(payload)},
        "original_files": originals[split],
        "protocol": {
            "normalization": "none",
            "sacrebleu_version": sacrebleu.__version__,
            "bleu": {"configuration": BLEU_OPTIONS, "signature": str(bleu.get_signature())},
            "moses": {"implementation": "sacremoses.MosesTokenizer", "version": version("sacremoses"),
                      "lang": "vi", "configuration": MOSES_OPTIONS},
            "chrfpp": {"configuration": CHRF_OPTIONS, "signature": str(chrf.get_signature())},
        },
        "scores": {"sacrebleu": bleu_score.score, "chrfpp": chrf_score.score},
    }
    output = metrics_dir / experiment_id / run_id / f"{split}.json"
    output.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=output.parent) as temporary:
        staged = Path(temporary) / output.name
        write_json(staged, result)
        staged.replace(output)
    return output, result


def compare(paths, output):
    results = [json.loads(Path(path).read_text(encoding="utf-8")) for path in paths]
    if len(results) < 2:
        raise ValueError("Provide results from at least two runs")
    fields = ("split", "sample_count", "original_files", "protocol")
    first = results[0]
    keys = {(result["experiment_id"], result["run_id"]) for result in results}
    if len(keys) != len(results) or any(result[field] != first[field] for result in results for field in fields):
        raise ValueError("Comparison requires distinct runs with the same split, corpus and metric protocol")
    column_names = ["experiment_id", "run_id", "split", "sample_count", "blank_predictions",
                    "model_name", "checkpoint", "sacrebleu", "chrfpp"]
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=column_names)
        writer.writeheader()
        for result in results:
            row = {column: result[column] for column in column_names if column in result}
            writer.writerow({**row, **{key: f"{score:.4f}" for key, score in result["scores"].items()}})
    return output


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    subcommands = parser.add_subparsers(dest="command", required=True)
    score = subcommands.add_parser("score")
    score.add_argument("predictions", type=Path)
    score.add_argument("--experiment-id", required=True)
    score.add_argument("--run-id", required=True)
    score.add_argument("--split", choices=("dev", "test"), default="test")
    score.add_argument("--dataset-root", type=Path)
    comparison = subcommands.add_parser("compare")
    comparison.add_argument("results", nargs="+", type=Path)
    comparison.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    try:
        if args.command == "score":
            output, result = evaluate(args.predictions, args.experiment_id, args.run_id, args.split, args.dataset_root)
            print(result["scores"])
        else:
            output = compare(args.results, args.output)
    except (OSError, ValueError) as error:
        parser.exit(1, f"{error}\n")
    print(output)


if __name__ == "__main__":
    main()
