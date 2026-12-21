"""Select V7 on dev; test a frozen configuration and its ablations."""
import argparse
from itertools import product
import json
import os
from pathlib import Path

from consensus import features, lexical_table, translate
from generate import HERE, CFG, ROOT, V1, WORK, checked, sources
from research import PRIVATE, PUBLIC, best, measure
from run import EXPERIMENT, sha256, write_json

NAME = 'baseline_1_v7'
RESULTS = ROOT / 'metrics' / EXPERIMENT / NAME
LOCK = RESULTS / 'dev_selection.json'


def fingerprint():
    return {p: sha256((HERE / p).read_bytes()) for p in (
        'consensus.py', 'experiment_v7.py', 'research.py', 'confidence.py',
        'generate.py', 'config.json', 'candidates.py', 'postedit.py', 'run.py',
        '../../evaluation/evaluate.py', '../../preprocessing/dataset.py')}


def load_split(split, beams):
    key = 'dev_sha256' if split == 'dev' else 'test_sha256'
    metadata = PUBLIC / ('dev_selection.json' if split == 'dev' else 'test_comparison.json')
    payload = (PRIVATE / f'{split}.json').read_bytes()
    if sha256(payload) != json.loads(metadata.read_bytes())[key]:
        raise ValueError('V6 candidate checksum mismatch')
    rows = json.loads(payload)
    nbest = (beams / f'{split}.json').read_bytes()
    hypotheses = {}
    for (sid, src), record in zip(sources(split), json.loads(nbest), strict=True):
        if (set(record) != {'source', 'sample_id', 'hypotheses'} or
                record['sample_id'] != sid or record['source'] != src or rows[sid]['source'] != src):
            raise ValueError('Unaligned beam cache')
        hyps = record['hypotheses']
        if len(hyps) != 5 or hyps[0]['text'] != rows[sid]['base']:
            raise ValueError(f'E1 top-1 differs for {sid}')
        hypotheses[sid] = hyps
    if list(rows) != list(hypotheses) or len(rows) != 510:
        raise ValueError('Unexpected split or ID order')
    return rows, hypotheses, dict(beam_sha256=sha256(nbest), edits_sha256=sha256(payload))


def grid():
    for c, w, n in [(0, 0, 0), (0, 0, 1), (0, 0, 3), (5, 0, 0), (5, 3, 0)]:
        yield dict(consensus=c, coverage=w, edits=n)
    for c, w, n in product([4, 5, 6], [0, 2, 3], [1, 3]):
        yield dict(consensus=c, coverage=w, edits=n)


def main(split, beams):
    os.chdir(ROOT)
    RESULTS.mkdir(parents=True, exist_ok=True)
    if split == 'test':
        lock = json.loads(LOCK.read_bytes())
        if lock['code'] != fingerprint() or lock['chosen'] != best(lock['trials'])['policy']:
            raise ValueError('Changed code or dev choice')
        winner = lock['chosen']
        policies = [(NAME, winner),
                    (NAME + '_no_edits', dict(winner, edits=0)),
                    (NAME + '_one_edit', dict(winner, edits=1))]
    else:
        policies = [(f'{NAME}_dev_{i:02}', p) for i, p in enumerate(grid())]

    rows, hypotheses, inputs = load_split(split, beams)
    with checked(V1 / 'train.jsonl').open(encoding='utf8') as stream:
        table = lexical_table(map(json.loads, stream))
    vectors = {sid: features(row['source'], hypotheses[sid], table) for sid, row in rows.items()}
    plans = []
    for name, policy in policies:
        predictions = []
        for sid, row in rows.items():
            text = translate(row, hypotheses[sid], vectors[sid], policy)
            predictions.append(dict(sample_id=sid, source=row['source'], prediction=text,
                                    experiment_id=EXPERIMENT, run_id=name,
                                    model_name='transformer_iwslt_de_en', checkpoint=CFG['checkpoint']))
        plans.append((name, policy, predictions))
    # No reference text enters feature extraction or candidate selection.
    results = measure(split, rows, plans)
    if split == 'dev':
        report = dict(code=fingerprint(), inputs=inputs, trials=results, chosen=best(results)['policy'])
        if LOCK.exists() and json.loads(LOCK.read_bytes()) != report:
            raise ValueError('Different dev experiment: use a new output directory')
        write_json(LOCK, report)
        print('Dev', best(results), sha256(LOCK.read_bytes()))
    else:
        report = dict(dev_lock=sha256(LOCK.read_bytes()), inputs=inputs,
                      results={name: trial for (name, _), trial in zip(policies, results)})
        write_json(RESULTS / 'ablation.json', report)
        print('Test', report)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('split', choices=('dev', 'test'))
    parser.add_argument('--beams', type=Path, default=WORK / 'beams')
    args = parser.parse_args()
    main(args.split, args.beams.resolve())
