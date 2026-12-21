"""Keep E1 unless a V7 change passes a dev-selected gate. No new translations."""
import argparse
import json
import math
import os
from pathlib import Path

from consensus import features, lexical_table, translate
import experiment_v7 as v7
from generate import HERE, CFG, ROOT, V1, WORK, checked
from research import best, measure
from run import EXPERIMENT, sha256, write_json

NAME = 'baseline_1_v8'
RESULTS = v7.RESULTS.parent / NAME
LOCK = RESULTS / 'dev_selection.json'
TOLERANCE = 0.05
CAPS = (100, 125, 150, 175, 200)


def evidence(row, hyps, table, policy):
    vectors = features(row['source'], hyps, table)
    raw = translate(row, hyps, vectors, dict(policy, edits=0))
    new = translate(row, hyps, vectors, policy)
    before, after = set(row['base'].split()), set(new.split())
    source = set(row['source'].split())

    def support(words):
        return math.fsum(math.sqrt(max(table.get((c, t), 0.) for c in source))
                         for t in sorted(words))

    # Lexical coverage change of the winning beam before Knowledge edits.
    winner = next(i for i, h in enumerate(hyps) if h['text'] == raw)
    return dict(new=new, knowledge=new != raw, added=support(after-before),
                removed=support(before-after), coverage=vectors[winner][2]-vectors[0][2])


def accepted(candidates, rule):
    if rule.get('positive_coverage'):
        return {sid for sid, item in candidates.items() if item['knowledge'] or item['coverage'] > 0}

    def order(sid):
        item = candidates[sid]
        gain = item['added'] - rule['penalty'] * item['removed']
        return (not item['knowledge'], -gain, sid)

    return set(sorted(candidates, key=order)[:rule['cap']])


def select(trials, baseline):
    ranked = [t for t in trials if 'cap' in t['policy']]

    def smallest(tolerance):
        eligible = [t for t in ranked if all(t[k] >= baseline[k]-tolerance
                                             for k in ('sacrebleu', 'chrfpp'))]
        # If no cap meets the stated tolerance, report the closest tested option.
        if not eligible:
            return max(ranked, key=lambda t: min(t[k]-baseline[k] for k in ('sacrebleu', 'chrfpp')))
        return min(eligible, key=lambda t: (t['changed'], -t['sacrebleu'], -t['chrfpp']))

    return {NAME: smallest(TOLERANCE)['policy'],
            NAME+'_strict': smallest(0)['policy'],
            NAME+'_100': best([t for t in ranked if t['policy']['cap'] == 100])['policy'],
            NAME+'_coverage': {'positive_coverage': True}}


def main(split, beams):
    os.chdir(ROOT)
    RESULTS.mkdir(parents=True, exist_ok=True)
    v7lock = json.loads(v7.LOCK.read_bytes())
    if v7lock['code'] != v7.fingerprint() or v7lock['chosen'] != best(v7lock['trials'])['policy']:
        raise ValueError('V7 code or policy changed')
    provenance = dict(v7_lock=sha256(v7.LOCK.read_bytes()),
                      code={f: sha256((HERE/f).read_bytes()) for f in ('experiment_v7.py','experiment_v8.py')})
    baseline = best(v7lock['trials'])
    if split == 'dev':
        rules = [dict(cap=n, penalty=p) for n in CAPS for p in (0., .5, 1.)]
        rules.append(dict(positive_coverage=True))
        policies = {f'{NAME}_dev_{i:02}': rule for i, rule in enumerate(rules)}
        expected = v7lock['inputs']
    else:
        lock = json.loads(LOCK.read_bytes())
        if lock['provenance'] != provenance or lock['chosen'] != select(lock['trials'], baseline):
            raise ValueError('Changed V8 code or dev selection')
        policies = lock['chosen']
        ablation = json.loads((v7.RESULTS/'ablation.json').read_bytes())
        if ablation['dev_lock'] != provenance['v7_lock']:
            raise ValueError('V7 test does not match V7 dev')
        expected = ablation['inputs']
        baseline = ablation['results'][v7.NAME]

    rows, hypotheses, inputs = v7.load_split(split, beams)
    if inputs != expected:
        raise ValueError('V7 inputs do not match')
    with checked(V1/'train.jsonl').open(encoding='utf8') as stream:
        table = lexical_table(map(json.loads, stream))
    items = {sid: evidence(row, hypotheses[sid], table, v7lock['chosen']) for sid, row in rows.items()}
    candidates = {sid: x for sid, x in items.items() if x['new'] != rows[sid]['base']}
    plans = []
    for name, rule in policies.items():
        keep = accepted(candidates, rule)
        predictions = [dict(sample_id=sid, source=row['source'], experiment_id=EXPERIMENT,
                            prediction=items[sid]['new'] if sid in keep else row['base'], run_id=name,
                            model_name='transformer_iwslt_de_en', checkpoint=CFG['checkpoint'])
                       for sid, row in rows.items()]
        plans.append((name, rule, predictions))

    # All decisions are made before reading V7 evaluation files or reference text.
    if len(candidates) != baseline['changed']:
        raise ValueError('V7 change count mismatch')
    if split == 'test':
        metric = json.loads((v7.RESULTS/'test.json').read_bytes())
        payload = Path(metric['predictions']['path']).read_bytes()
        if sha256(payload) != metric['predictions']['sha256'] or any(
                r['sample_id'] != sid or r['prediction'] != x['new']
                for r, (sid, x) in zip(map(json.loads, payload.splitlines()), items.items(), strict=True)):
            raise ValueError('Expected identical V7 predictions')
    trials = measure(split, rows, plans)
    if split == 'dev':
        report = dict(provenance=provenance, inputs=inputs, tolerance=TOLERANCE,
                      v7=baseline, trials=trials, chosen=select(trials, baseline))
        if LOCK.exists() and json.loads(LOCK.read_bytes()) != report:
            raise ValueError('Different dev experiment: use a new directory')
        write_json(LOCK, report)
        print('V8 dev', report['chosen'], sha256(LOCK.read_bytes()))
    else:
        for t in trials:
            t['reverted'] = baseline['changed']-t['changed']
            t['delta_vs_v7'] = {k: t[k]-baseline[k] for k in ('sacrebleu','chrfpp')}
            t['within_tolerance'] = min(t['delta_vs_v7'].values()) >= -TOLERANCE
        report = dict(dev_lock=sha256(LOCK.read_bytes()), inputs=inputs, v7=baseline,
                      results=dict(zip(policies, trials, strict=True)))
        write_json(RESULTS/'comparison.json', report)
        print('V8 test', trials)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('split', choices=('dev', 'test'))
    parser.add_argument('--beams', type=Path, default=WORK/'beams')
    args = parser.parse_args()
    main(args.split, args.beams.resolve())
