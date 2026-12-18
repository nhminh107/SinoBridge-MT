"""Dev selection and paired evaluation with the shared SN08 scorer."""
import json
import os
import sys
from pathlib import Path

from generate import CFG, ROOT, V1, WORK, HERE, checked, sources
from postedit import learn, learn_pairs, repair

sys.path.insert(0, str(ROOT / 'code/evaluation'))
from evaluate import evaluate
from dataset import load_corpus, sha256, write_json, write_jsonl

EXPERIMENT = 'e3_knowledge_v2'
RUN = 'baseline_1_v1'


def create_lexicon():
    knowledge = checked(Path(os.environ['SN08_DATASET_ROOT']) / 'knowledge.json')
    readings = {k: {v.casefold() for v in record['pronunciation_lookup']['pronunciations']
                    if v and len(v.split()) == 1}
                for k, record in json.loads(knowledge.read_bytes()).items()}
    with checked(V1 / 'train.jsonl').open(encoding='utf8') as stream:
        train = list(map(json.loads, stream))
    lexicon = learn(readings, train)
    return lexicon, learn_pairs(lexicon, train)


def translate(split, lexicon, policy):
    outputs = json.loads(checked(WORK / f'{split}.json').read_bytes())
    records = []
    edits = {}
    for key, src in sources(split):
        text = outputs.pop(key)
        if policy:
            text, changes = repair(src, text, lexicon[0], pairs=lexicon[1], **policy)
            if changes:
                edits[key] = changes
        records.append(dict(sample_id=key, source=src, prediction=text,
                            experiment_id=EXPERIMENT if policy else 'e1_fairseq',
                            model_name='transformer_iwslt_de_en', checkpoint=CFG['checkpoint']))
    if outputs:
        raise ValueError('Unexpected translation IDs')
    return records, edits


def score(split, lexicon, policy, name, publish=False):
    records, edits = translate(split, lexicon, policy)
    # References are attached only after the translations are final.
    gold, files = load_corpus(splits=(split,))
    if files[split] != json.loads((V1 / 'manifest.json').read_bytes())['original_files'][split]:
        raise ValueError('Original split has changed')
    for row, ref in zip(records, gold[split], strict=True):
        if row['sample_id'] != ref['sample_id'] or row['source'] != ref['source']:
            raise ValueError('Misaligned sources')
        row['reference'] = ref['reference']
        row['run_id'] = name
    exp = records[0]['experiment_id']
    base = Path('.') if publish else WORK / 'selection'
    pred = base / 'predictions' / exp / name / f'{split}.jsonl'
    pred.parent.mkdir(parents=True, exist_ok=True)
    write_jsonl(pred, records)
    write_json(pred.with_suffix('.edits.json'), edits)
    _, result = evaluate(pred, exp, name, split, metrics_dir=base / 'metrics')
    return dict(policy=policy, changed=len(edits), edits=sum(map(len, edits.values())),
                **result['scores'])


def select(lexicon):
    trials = [score('dev', lexicon, None, 'control')]
    for mode in CFG['modes']:
        for threshold in CFG['thresholds']:
            for anchors in CFG['anchors']:
                policy = dict(mode=mode, threshold=threshold, anchors=anchors)
                trials.append(score('dev', lexicon, policy, f'dev_{mode}_{threshold}_{anchors}'))
    best = max(trials[1:], key=lambda t: (t['sacrebleu'], t['chrfpp'], -t['edits']))
    return dict(dev=trials, selected=best['policy'], lexicon_size=len(lexicon[0]), pair_count=len(lexicon[1]))


def main():
    os.chdir(ROOT)
    lexicon = create_lexicon()
    report = select(lexicon)
    write_json(WORK / 'selection.json', report)
    print(json.dumps(report, indent=2), flush=True)
    if '--dev-only' in sys.argv:
        return
    if report['selected'] != CFG['locked_policy']:
        raise ValueError('Dev selection differs from the locked experiment')
    control = list(json.loads(checked(WORK / 'test.json').read_bytes()).values())
    if control != (ROOT / 'code/fairseq/output/baseline3.vi').read_text(encoding='utf8').splitlines():
        raise ValueError('E1 does not reproduce the published translations')
    report['test_control'] = score('test', lexicon, None, 'baseline3_replay_an', True)
    report['test_e3'] = score('test', lexicon, report['selected'], RUN, True)
    report['sha256'] = {p.name: sha256(p.read_bytes()) for p in
                        [HERE / 'config.json', WORK / 'dev.json', WORK / 'test.json']}
    write_json(Path('metrics') / EXPERIMENT / RUN / 'selection.json', report)
    write_json(WORK / 'lexicon.json', dict(sounds=lexicon[0], pairs=sorted(lexicon[1])))
    print(report['test_control'], report['test_e3'])


if __name__ == '__main__':
    main()
