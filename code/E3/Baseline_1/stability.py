"""Paired sentence bootstrap and single-edit sensitivity for reported BLEU."""
import json
import os
from pathlib import Path

import numpy as np
from generate import ROOT
from research import PUBLIC
from run import EXPERIMENT, sha256, write_json
from evaluate import BLEU, BLEU_OPTIONS, MosesTokenizer, MOSES_OPTIONS


def read(run):
    result = json.loads((Path('metrics') / run / 'test.json').read_bytes())
    payload = Path(result['predictions']['path']).read_bytes()
    if sha256(payload) != result['predictions']['sha256']:
        raise ValueError('Predictions differ from recorded run')
    return list(map(json.loads, payload.decode().splitlines())), result


def main():
    os.chdir(ROOT)
    seed, repeats = 42, 5000
    baseline, meta = read('e1_fairseq/baseline3_replay_an')
    rng = np.random.default_rng(seed)
    n = len(baseline)
    indices = rng.integers(n, size=(repeats, n))
    tokenizer = MosesTokenizer(lang='vi')
    metric = BLEU(**BLEU_OPTIONS)

    def tokenize(rows, field):
        return [tokenizer.tokenize(r[field], **MOSES_OPTIONS) for r in rows]

    refs = [tokenize(baseline, 'reference')]

    def stats(rows, expected):
        # Additive counts from SacreBLEU 2.6.0. Verify the full corpus first.
        values = np.asarray(metric._extract_corpus_statistics(tokenize(rows, 'prediction'), refs))
        if abs(score(values.sum(axis=0))-expected['scores']['sacrebleu']) > 1e-9:
            raise ValueError('Inconsistent BLEU statistics')
        return values

    def score(counts):
        return metric._compute_score_from_stats(counts.tolist()).score

    def bootstrap(values):
        return np.array([score(values[i].sum(axis=0)) for i in indices])

    base = stats(baseline, meta)
    base_scores = bootstrap(base)
    summary = dict(seed=seed, paired_resamples=repeats, sample_count=n, vs_e1={})
    for version in ['v1', 'v3', 'v4', 'v5', 'v6']:
        rows, result = read(f'{EXPERIMENT}/baseline_1_{version}')
        if result['protocol'] != meta['protocol'] or any(
                a[k] != b[k] for a, b in zip(rows, baseline, strict=True)
                for k in ['sample_id', 'source', 'reference']):
            raise ValueError('Evaluation mismatch')
        values = stats(rows, result)
        delta = bootstrap(values) - base_scores
        changed = [i for i, r in enumerate(rows) if r['prediction'] != baseline[i]['prediction']]
        total = values.sum(axis=0)
        original = score(base.sum(axis=0))
        reverted = [score(total - values[i] + base[i]) - original for i in changed]
        summary['vs_e1'][version] = dict(
            delta=score(total)-original, changed=len(changed),
            percentile_95=np.quantile(delta, [.025,.975]).tolist(),
            single_revert_delta_range=[min(reverted), max(reverted)])
    write_json(PUBLIC / 'stability.json', summary)
    print(summary)


if __name__ == '__main__':
    main()
