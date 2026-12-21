"""Explain corpus BLEU changes using only the scored, private predictions."""
import json
import os

from generate import ROOT
from run import EXPERIMENT, write_json
from stability import BLEU, BLEU_OPTIONS, MOSES_OPTIONS, MosesTokenizer, read


def main():
    os.chdir(ROOT)
    metric = BLEU(**BLEU_OPTIONS)
    tokenizer = MosesTokenizer(lang='vi')
    report = {}
    expected = None
    for run in ('e1_fairseq/baseline3_replay_an', f'{EXPERIMENT}/baseline_1_v6',
                f'{EXPERIMENT}/baseline_1_v7_no_edits', f'{EXPERIMENT}/baseline_1_v7'):
        rows, meta = read(run)
        keys = [(r['sample_id'], r['source'], r['reference']) for r in rows]
        if expected is None:
            expected = keys
        if keys != expected or len(rows) != 510 or meta['blank_predictions']:
            raise ValueError(f'Mismatched test predictions for {run}')

        def tokenize(field):
            return [tokenizer.tokenize(r[field], **MOSES_OPTIONS) for r in rows]

        result = metric.corpus_score(tokenize('prediction'), [tokenize('reference')])
        if abs(result.score - meta['scores']['sacrebleu']) > 1e-9:
            raise ValueError(f'BLEU mismatch for {run}')
        report[run] = dict(bleu=result.score, brevity_penalty=result.bp,
                           system_tokens=result.sys_len, reference_tokens=result.ref_len,
                           precisions_percent=result.precisions)
    write_json(ROOT / 'metrics' / EXPERIMENT / 'baseline_1_v7' / 'bleu_details.json', report)
    print(json.dumps(report, indent=2))


if __name__ == '__main__':
    main()
