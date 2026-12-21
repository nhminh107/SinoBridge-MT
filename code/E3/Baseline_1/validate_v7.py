"""Paired stability of V7 on SN08 and restricted export for annotation."""
import os
import json
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED

import numpy as np
from experiment_v7 import NAME, RESULTS
from run import EXPERIMENT, ROOT, write_json
from stability import read, BLEU, BLEU_OPTIONS, MosesTokenizer, MOSES_OPTIONS
from export_handoff import review_sheet


def main():
    os.chdir(ROOT)
    runs = {'e1': 'e1_fairseq/baseline3_replay_an',
            'v6': f'{EXPERIMENT}/baseline_1_v6',
            'no_edits': f'{EXPERIMENT}/{NAME}_no_edits',
            'one_edit': f'{EXPERIMENT}/{NAME}_one_edit',
            'v7': f'{EXPERIMENT}/{NAME}'}
    base, meta = read(runs['e1'])
    tokenizer = MosesTokenizer(lang='vi')
    bleu = BLEU(**BLEU_OPTIONS)
    n, seed, repeats = len(base), 42, 5000
    indices = np.random.default_rng(seed).integers(n, size=(repeats, n))

    def tokens(rows, key):
        return [tokenizer.tokenize(r[key], **MOSES_OPTIONS) for r in rows]

    def score(counts):
        return bleu._compute_score_from_stats(counts.tolist()).score

    refs = [tokens(base, 'reference')]
    draws, scores, outputs = {}, {}, {}
    for key, run in runs.items():
        rows, result = read(run)
        if (n != 510 or result['blank_predictions'] or result['protocol'] != meta['protocol']
                or any(a[k] != b[k] for a, b in zip(rows, base, strict=True)
                       for k in ('sample_id', 'source', 'reference'))):
            raise ValueError('Inconsistent evaluation: ' + key)
        stats = np.array(bleu._extract_corpus_statistics(tokens(rows, 'prediction'), refs))
        scores[key] = result['scores']
        if abs(score(stats.sum(0)) - scores[key]['sacrebleu']) > 1e-9:
            raise ValueError('Score mismatch')
        outputs[key] = [r['prediction'] for r in rows]
        draws[key] = np.array([score(stats[i].sum(0)) for i in indices])
    comparisons = {}
    for k in ('e1', 'v6', 'no_edits', 'one_edit'):
        comparisons[k] = dict(
            changed=sum(x != y for x, y in zip(outputs[k], outputs['v7'])),
            delta_bleu=scores['v7']['sacrebleu']-scores[k]['sacrebleu'],
            delta_chrfpp=scores['v7']['chrfpp']-scores[k]['chrfpp'],
            bleu_percentile_95=np.quantile(draws['v7']-draws[k], [.025, .975]).tolist())
    write_json(RESULTS/'stability.json', dict(seed=seed, paired_resamples=repeats,
               sample_count=n, scores=scores, v7_minus=comparisons))
    rows, metric = read(runs['v7'])
    folder = ROOT/'artifacts/e3_an/v7'
    folder.mkdir(parents=True, exist_ok=True)
    review = folder/'review.csv'
    review_sheet(review, rows)
    path = Path(metric['predictions']['path'])
    with ZipFile(folder/'V7_review_private.zip', 'w', compression=ZIP_DEFLATED) as z:
        z.write(path, path.as_posix())
        z.write(review, review.name)
    print('V7', scores['v7'], comparisons)


if __name__ == '__main__':
    main()
