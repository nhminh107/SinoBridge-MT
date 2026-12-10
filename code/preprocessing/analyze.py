"""Audit the original corpus and export local statistics and review queues."""
import argparse
from collections import Counter, defaultdict
import csv
from itertools import combinations
import math
from pathlib import Path
from statistics import mean, median, quantiles
import unicodedata

from dataset import ROOT, SIDES, load_corpus, pair_key, write_json

OUTPUT = ROOT / "artifacts/data_analysis"
REVIEW_LIMIT = 40


def source_tokens(text):
    return [char for char in text if not char.isspace()]


def reference_tokens(text):
    return text.split()


def describe(texts, tokenize):
    tokenized = list(map(tokenize, texts))
    lengths = list(map(len, tokenized))
    vocabulary = {token for sentence in tokenized for token in sentence}
    return {
        "vocabulary": len(vocabulary),
        "tokens": sum(lengths),
        "min": min(lengths),
        "median": median(lengths),
        "mean": round(mean(lengths), 2),
        "p95": round(quantiles(lengths, n=100, method="inclusive")[94], 2),
        "max": max(lengths),
    }, lengths


def count_unicode(texts):
    unusual = Counter(
        f"U+{ord(char):04X}" for text in texts for char in text
        if unicodedata.category(char) in {"Cc", "Cf", "Cs", "Co", "Cn", "Zl", "Zp"} or char == "\ufffd"
    )
    return {
        "non_nfc_rows": sum(text != unicodedata.normalize("NFC", text) for text in texts),
        "edge_whitespace_rows": sum(text != text.strip() for text in texts),
        "unusual_codepoints": dict(sorted(unusual.items())),
    }


def leakage_report(keys):
    overlaps = {}
    for left, right in combinations(keys, 2):
        overlaps[f"{left}/{right}"] = {}
        for label, project in {
            "pair": lambda key: key,
            "source": lambda key: key[0],
            "reference": lambda key: key[1],
        }.items():
            left_counts = Counter(map(project, keys[left]))
            right_counts = Counter(map(project, keys[right]))
            shared = left_counts.keys() & right_counts.keys()
            overlaps[f"{left}/{right}"][label] = {
                "unique": len(shared),
                "rows_left": sum(left_counts[key] for key in shared),
                "rows_right": sum(right_counts[key] for key in shared),
            }
    return overlaps


def find_alignment_candidates(rows, keys, lengths):
    src_lengths, ref_lengths = lengths["train"]
    unique = {}
    for index, key in enumerate(keys["train"]):
        if all(key):
            unique.setdefault(key, index)
    ratios = {index: math.log((ref_lengths[index] + 1) / (src_lengths[index] + 1))
              for index in unique.values()}
    center = median(ratios.values())
    mad = median(abs(ratio - center) for ratio in ratios.values())
    threshold = max(3.5 * 1.4826 * mad, math.log(2))

    references = defaultdict(set)
    for source, reference in unique:
        references[source].add(reference)
    candidates = []
    for (source, _), index in unique.items():
        deviation = abs(ratios[index] - center)
        flags = []
        if deviation >= threshold:
            flags.append("length_ratio_outlier")
        if len(references[source]) > 1:
            flags.append("same_source_multiple_references")
        if any("\ufffd" in text for text in keys["train"][index]):
            flags.append("unicode_replacement_character")
        if flags:
            candidates.append({
                **rows["train"][index],
                "reason": "|".join(flags),
                "source_length": src_lengths[index],
                "reference_length": ref_lengths[index],
                "log_ratio_deviation": round(deviation, 6),
            })
    candidates.sort(key=lambda row: (
        "unicode_replacement_character" not in row["reason"],
        -len(row["reason"].split("|")),
        -row["log_ratio_deviation"],
        row["sample_id"],
    ))
    return candidates, {"median_log_ratio": center, "mad": mad, "min_log_ratio_deviation": threshold}


def write_review(output, candidates):
    fields = ["sample_id", "original_source", "original_reference", "reason", "source_length",
              "reference_length", "log_ratio_deviation", "status", "notes", "source", "reference"]
    for name, records in (
        ("alignment_candidates.csv", candidates),
        ("review_fairseq.csv", candidates[:REVIEW_LIMIT:2]),
        ("review_llm.csv", candidates[1:REVIEW_LIMIT:2]),
    ):
        with (output / name).open("w", encoding="utf-8", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=fields)
            writer.writeheader()
            for row in records:
                original = {**row, "original_source": row["source"], "original_reference": row["reference"]}
                writer.writerow({**original, "source": "", "reference": ""})


def plot_lengths(output, lengths):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig, axes = plt.subplots(1, 2, figsize=(11, 4.2), layout="constrained")
    for index, axis in enumerate(axes):
        upper = max(max(values[index]) for values in lengths.values())
        bins = [1 + upper * step / 35 for step in range(36)]
        bins[0] = 0
        for split, values in lengths.items():
            axis.hist(values[index], bins=bins, weights=[100 / len(values[index])] * len(values[index]),
                      histtype="step", linewidth=1.7, label=split)
        axis.set_yscale("log")
        axis.set_xlabel(("Chinese non-whitespace code points", "Vietnamese whitespace tokens")[index])
        axis.set_ylabel("Samples per bin (%)")
        axis.grid(axis="y", alpha=0.23)
        axis.legend()
    fig.suptitle("SN08 original corpus | sentence lengths", fontsize=14)
    fig.savefig(output / "length_distribution.png", dpi=170)
    plt.close(fig)


def analyze(rows, files, output=OUTPUT):
    output.mkdir(parents=True, exist_ok=True)
    keys, lengths, split_summary = {}, {}, {}
    for split, records in rows.items():
        keys[split] = list(map(pair_key, records))
        raw_pairs = [tuple(row[side] for side in SIDES) for row in records]
        source, reference = zip(*keys[split], strict=True)
        source_stats, source_lengths = describe(source, source_tokens)
        reference_stats, reference_lengths = describe(reference, reference_tokens)
        lengths[split] = (source_lengths, reference_lengths)
        split_summary[split] = {
            "pairs": len(records),
            "missing_source": source.count(""),
            "missing_reference": reference.count(""),
            "exact_duplicate_pair_rows": len(records) - len(set(raw_pairs)),
            "normalized_duplicate_pair_rows": len(records) - len(set(keys[split])),
            "normalized_duplicate_source_rows": len(records) - len(set(source)),
            "normalized_duplicate_reference_rows": len(records) - len(set(reference)),
            "normalized_changed_rows": sum(raw != key for raw, key in zip(raw_pairs, keys[split], strict=True)),
            "source": {**source_stats, **count_unicode([pair[0] for pair in raw_pairs])},
            "reference": {**reference_stats, **count_unicode([pair[1] for pair in raw_pairs])},
        }
    candidates, alignment = find_alignment_candidates(rows, keys, lengths)
    summary = {
        "splits": split_summary,
        "cross_split_normalized_overlap": leakage_report(keys),
        "alignment": {
            **alignment,
            "candidate_count": len(candidates),
            "reason_counts": dict(Counter(flag for row in candidates for flag in row["reason"].split("|"))),
            "queued_fairseq": len(candidates[:REVIEW_LIMIT:2]),
            "queued_llm": len(candidates[1:REVIEW_LIMIT:2]),
        },
        "original_files": files,
    }
    write_json(output / "statistics.json", summary)
    write_review(output, candidates)
    plot_lengths(output, lengths)
    return summary


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset-root", type=Path)
    args = parser.parse_args()
    report = analyze(*load_corpus(args.dataset_root))
    print(OUTPUT)
    print(report["alignment"])
