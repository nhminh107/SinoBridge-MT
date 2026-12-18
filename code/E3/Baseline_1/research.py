"""Select post-editing variants on dev, then replay only locked policies on test."""
import argparse
import itertools
import json
import os
from pathlib import Path

from candidates import build
from confidence import prepare
from generate import CFG, HERE, ROOT, WORK, V1, checked, sources
from run import EXPERIMENT, evaluate, load_corpus, sha256, write_json, write_jsonl

PRIVATE = WORK / 'research'
PUBLIC = ROOT / 'metrics' / EXPERIMENT / 'baseline_1_research'
LOCK = PUBLIC / 'dev_selection.json'
FILES = ['generate.py', 'config.json', 'candidates.py', 'confidence.py', 'postedit.py',
         'run.py', 'research.py', '../../evaluation/evaluate.py']


def fingerprints():
    return {f: sha256((HERE / f).read_bytes()) for f in FILES}


def grid():
    for version in ('v3', 'v4'):
        for support, ratio, insert in itertools.product(
                [0, 2] if version == 'v3' else [2, 5], [.45, .8], [False, True]):
            yield dict(version=version, support=support, ratio=ratio, insert=insert)
    for version in ('v5', 'v6'):
        for confidence, loss in itertools.product([.25, .55, .85], [.025, .075, .15]):
            yield dict(version=version, confidence=confidence, loss=loss)


def choose(row, rule):
    version = rule['version']
    options = []
    for alt in row['alternatives']:
        if not alt['usable']:
            continue
        if version in ('v3', 'v4'):
            if alt['kind'] == 'single' or (version == 'v3' and alt['kind'] != 'entity'):
                continue
            if alt['support'] < rule['support'] or alt['ratio'] < rule['ratio']:
                continue
            if alt['insertion'] and not rule['insert']:
                continue
            rank = (alt['matches'], alt['ratio'], alt['support'], not alt['insertion'])
        else:
            if version == 'v5' and alt['kind'] != 'single':
                continue
            if alt['confidence'] > rule['confidence'] or alt['loss'] > rule['loss']:
                continue
            # Combine sentence likelihood and the reliability of a multiword cue.
            bonus = .05 * alt['ratio'] if alt['support'] >= 2 else 0.
            rank = (bonus - alt['loss'], alt['matches'])
        options.append((rank, alt['text']))
    return max(options)[1] if options else row['base']


def materialize(rows, policy, name):
    predictions = []
    for key, row in rows.items():
        text = choose(row, policy)
        predictions.append(dict(sample_id=key, source=row['source'], prediction=text,
                                experiment_id=EXPERIMENT, run_id=name,
                                model_name='transformer_iwslt_de_en', checkpoint=CFG['checkpoint']))
    return predictions


def measure(split, rows, plans):
    # All decisions across runs are fixed before opening references.
    gold, files = load_corpus(splits=(split,))
    manifest = json.loads((V1 / 'manifest.json').read_bytes())
    if files[split] != manifest['original_files'][split]:
        raise ValueError('Original corpus mismatch')
    results = []
    base = PRIVATE if split == 'dev' else Path('.')
    for name, rule, records in plans:
        changes = {}
        for record, ref in zip(records, gold[split], strict=True):
            key = record['sample_id']
            if key != ref['sample_id'] or record['source'] != ref['source']:
                raise ValueError('Split misalignment')
            record['reference'] = ref['reference']
            if record['prediction'] != rows[key]['base']:
                changes[key] = dict(before=rows[key]['base'], after=record['prediction'])
        path = base / 'predictions' / EXPERIMENT / name / f'{split}.jsonl'
        path.parent.mkdir(parents=True, exist_ok=True)
        write_jsonl(path, records)
        write_json(path.with_suffix('.edits.json'), changes)
        _, result = evaluate(path, EXPERIMENT, name, split, metrics_dir=base / 'metrics')
        results.append(dict(policy=rule, changed=len(changes), **result['scores']))
    return results


def best(trials):
    return max(trials, key=lambda t: (t['sacrebleu'], t['chrfpp'], -t['changed']))


def select(rows):
    plans = []
    for i, rule in enumerate(grid()):
        name = f"baseline_1_{rule['version']}_dev_{i:02}"
        plans.append((name, rule, materialize(rows, rule, name)))
    trials = measure('dev', rows, plans)
    winners = {v: best([t for t in trials if t['policy']['version'] == v])
               for v in ('v3', 'v4', 'v5', 'v6')}
    v1 = json.loads((PUBLIC.parent / 'baseline_1_v1/selection.json').read_bytes())
    control = next(t for t in v1['dev'] if t['policy'] == v1['selected'])
    finalists = {'v1': control, **winners}
    overall = best(finalists.values())
    report = dict(code= fingerprints(), dev_sha256=sha256((PRIVATE/'dev.json').read_bytes()),
                  trials=trials, finalists=finalists,
                  chosen=next(k for k, t in finalists.items() if t == overall))
    if LOCK.exists() and json.loads(LOCK.read_bytes()) != report:
        raise ValueError('Dev results differ from the frozen selection. Use a new experiment ID.')
    write_json(LOCK, report)
    print(finalists, report['chosen'])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('stage', choices=['dev', 'test'])
    split = parser.parse_args().stage
    os.chdir(ROOT)
    for folder in (PRIVATE, PUBLIC):
        folder.mkdir(parents=True, exist_ok=True)
    if split == 'test':
        lock = json.loads(LOCK.read_bytes())
        if lock['code'] != fingerprints():
            raise ValueError('Implementation changed after dev selection')
    table = build()
    rows = prepare(split, table)
    write_json(PRIVATE / f'{split}.json', rows)
    if split == 'dev':
        select(rows)
        return
    plans = []
    for version, winner in lock['finalists'].items():
        if version == 'v1':
            continue
        name = 'baseline_1_' + version
        rule = winner['policy']
        plans.append((name, rule, materialize(rows, rule, name)))
    tests = measure(split, rows, plans)
    report = dict(locked_choice=lock['chosen'], lock_sha256=sha256(LOCK.read_bytes()),
                  results=tests, test_sha256=sha256((PRIVATE/'test.json').read_bytes()))
    write_json(PUBLIC / 'test_comparison.json', report)
    print(report)


if __name__ == '__main__':
    main()
