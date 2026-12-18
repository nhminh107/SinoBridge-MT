"""Score target alternatives by teacher forcing the frozen E1 Transformer."""
import math
import json
from dataclasses import asdict
from generate import checked, WORK, load_model, sources
from candidates import propose


def score_targets(model, vocab, sp, items):
    import torch
    from fairseq.data.data_utils import collate_tokens

    def encode(text):
        ids = [vocab.index(t) for t in sp.encode(text, out_type=str)]
        return torch.tensor(ids + [vocab.eos()], dtype=torch.long)

    encoded = [(key, encode(src), encode(text)) for key, src, text in items]
    encoded.sort(key=lambda item: -len(item[2]))
    results = {}
    with torch.inference_mode():
        for start in range(0, len(encoded), 12):
            batch = encoded[start:start+12]
            keys, src, tgt = zip(*batch)
            tokens = collate_tokens(src, vocab.pad(), left_pad=True)
            lengths = torch.tensor(list(map(len, src)))
            labels = collate_tokens(tgt, vocab.pad())
            previous = collate_tokens(tgt, vocab.pad(), eos_idx=vocab.eos(),
                                      move_eos_to_beginning=True)
            logits, _ = model(tokens, lengths, previous)
            values = logits.log_softmax(-1).gather(2, labels.unsqueeze(-1)).squeeze(-1)
            for key, target, row in zip(keys, tgt, values):
                scores = row[:len(target)].tolist()
                if not all(map(math.isfinite, scores)):
                    raise ValueError('Invalid model probabilities')
                results[key] = (target.tolist(), scores)
    return results


def compare(original, candidate):
    ids, base = original
    alt, probs = candidate
    pos = next((i for i, (a, b) in enumerate(zip(ids, alt)) if a != b), None)
    if pos is None:
        return None
    # Positive loss = changed translation costs more nats per target token.
    return dict(confidence=math.exp(base[pos]),
                loss=sum(base)/len(base) - sum(probs)/len(probs))


def prepare(split, table):
    original = json.loads(checked(WORK / f'{split}.json').read_bytes())
    rows = {}
    items = []
    for key, source in sources(split):
        base = original[key]
        alts = propose(source, base, table)
        rows[key] = dict(source=source, base=base, alternatives=[])
        if not alts:
            continue
        rows[key]['alternatives'] = [asdict(a) for a in alts]
        for text in sorted({base, *(a.text for a in alts)}):
            items.append(((key, text), source, text))
    print(split, 'targets to score', len(items), flush=True)
    model, vocab, sp = load_model()
    scores = score_targets(model, vocab, sp, items)
    for key, row in rows.items():
        for alt in row['alternatives']:
            before, after = scores[key, row['base']], scores[key, alt['text']]
            delta = compare(before, after)
            alt['usable'] = delta is not None and vocab.unk() not in after[0]
            if delta:
                alt.update(delta)
    return rows
