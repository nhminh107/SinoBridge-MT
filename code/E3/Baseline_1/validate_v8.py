"""Verify that V8 only reverts V7 changes and measure paired BLEU uncertainty."""
import json
import os
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED

import numpy as np

from experiment_v8 import NAME, RESULTS, LOCK, WORK, ROOT, EXPERIMENT
from export_handoff import review_sheet
from run import sha256, write_json
from stability import read, BLEU, BLEU_OPTIONS, MosesTokenizer, MOSES_OPTIONS


def main():
    os.chdir(ROOT)
    report = json.loads((RESULTS/'comparison.json').read_bytes())
    if report['dev_lock'] != sha256(LOCK.read_bytes()):
        raise ValueError('Dev lock mismatch')
    base, meta = read('e1_fairseq/baseline3_replay_an')
    previous, _ = read(f'{EXPERIMENT}/baseline_1_v7')
    tok = MosesTokenizer(lang='vi')
    bleu = BLEU(**BLEU_OPTIONS)
    indices = np.random.default_rng(42).integers(510, size=(5000, 510))

    def tokenize(rows, key):
        return [tok.tokenize(row[key], **MOSES_OPTIONS) for row in rows]

    references = [tokenize(base, 'reference')]

    def bootstrap(rows, target):
        if len(rows) != 510 or any(row[k] != original[k] for row, original in zip(rows, base, strict=True)
                                   for k in ('sample_id', 'source', 'reference')):
            raise ValueError('Mismatched examples')
        stats = np.array(bleu._extract_corpus_statistics(tokenize(rows, 'prediction'), references))

        def score(values):
            return bleu._compute_score_from_stats(values.sum(axis=0).tolist()).score

        if abs(score(stats)-target) > 1e-9:
            raise ValueError('Corpus BLEU mismatch')
        return np.array([score(stats[idx]) for idx in indices])

    before = bootstrap(previous, report['v7']['sacrebleu'])
    results = {}
    for run, trial in report['results'].items():
        rows, scores = read(f'{EXPERIMENT}/{run}')
        if scores['protocol'] != meta['protocol'] or scores['blank_predictions'] or any(
                scores['scores'][k] != trial[k] for k in ('sacrebleu','chrfpp')):
            raise ValueError('Score mismatch')
        changed = reverted = 0
        for e1, v7, v8 in zip(base, previous, rows, strict=True):
            if v8['prediction'] not in (e1['prediction'], v7['prediction']):
                raise ValueError('Unexpected new translation')
            changed += v8['prediction'] != e1['prediction']
            reverted += v8['prediction'] != v7['prediction']
        if (changed, reverted) != (trial['changed'], trial['reverted']):
            raise ValueError('Change count mismatch')
        draws = bootstrap(rows, trial['sacrebleu'])
        results[run] = dict(changed=changed, reverted=reverted,
                            bleu_delta_vs_v7_95=np.quantile(draws-before, [.025,.975]).tolist())
        if run == NAME:
            folder = WORK/'v8'
            folder.mkdir(parents=True, exist_ok=True)
            sheet = folder/'review.csv'
            review_sheet(sheet, rows)
            path = Path(scores['predictions']['path'])
            with ZipFile(folder/'V8_review_private.zip', 'w', compression=ZIP_DEFLATED) as z:
                z.write(path, path.as_posix())
                z.write(sheet, sheet.name)
    write_json(RESULTS/'stability.json', dict(seed=42, paired_resamples=5000, results=results))
    print(results)


if __name__ == '__main__':
    main()
