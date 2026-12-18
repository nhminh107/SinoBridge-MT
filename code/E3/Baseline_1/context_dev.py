"""Reproduce the earlier V2 pilot on dev only."""
from collections import Counter
import json
from math import log1p
import os

from generate import checked, WORK, V1, sources, ROOT
from postedit import repair
from research import PUBLIC, PRIVATE, measure
from run import EXPERIMENT, CFG, write_json


def evidence(words, index, counts):
    padded = ['<s>'] + words + ['</s>']
    return sum(log1p(counts[tuple(padded[k:k+n])]) for n in (2, 3)
               for k in range(max(0, index+2-n), min(index+2, len(padded)-n+1)))


def contextualize(text, edits, margin, counts):
    words = text.split()
    final = words.copy()
    for edit in edits:
        i = edit['index']
        candidate = words.copy()
        candidate[i] = edit['after']
        if evidence(candidate, i, counts) > evidence(words, i, counts) + margin:
            final[i] = edit['after']
    return ' '.join(final) if final != words else text


def main():
    os.chdir(ROOT)
    counts = Counter()
    with checked(V1 / 'train.jsonl').open(encoding='utf8') as stream:
        for row in map(json.loads, stream):
            seq = ['<s>'] + row['reference'].split() + ['</s>']
            for n in (2, 3):
                counts.update(zip(*(seq[i:] for i in range(n))))
    lex = json.loads((WORK/'lexicon.json').read_bytes())
    pairs = set(lex['pairs'])
    base = json.loads(checked(WORK/'dev.json').read_bytes())
    rows = {k: dict(base=base[k]) for k in base}
    plans = []
    for mode, threshold in [('pair', 0.3), ('plain', 0.5), ('plain', 0.3)]:
        for margin in (0, 2, 4):
            name = f'baseline_1_v2_dev_{len(plans)}'
            records = []
            for key, src in sources('dev'):
                _, edits = repair(src, base[key], lex['sounds'], threshold, 1, mode, pairs)
                text = contextualize(base[key], edits, margin, counts)
                records.append(dict(sample_id=key, source=src, prediction=text,
                                    experiment_id=EXPERIMENT, run_id=name,
                                    model_name='transformer_iwslt_de_en', checkpoint=CFG['checkpoint']))
            plans.append((name, dict(mode=mode, threshold=threshold, margin=margin), records))
    PUBLIC.mkdir(parents=True, exist_ok=True)
    write_json(PUBLIC / 'context_dev.json', measure('dev', rows, plans))


if __name__ == '__main__':
    main()
