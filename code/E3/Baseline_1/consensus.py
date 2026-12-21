"""V7: consensus of E1 hypotheses followed by independent Knowledge edits."""
from collections import Counter
from itertools import chain
import math

import numpy as np


def lexical_table(train, iterations=6):
    """IBM Model 1 without a NULL token. EM normalizes over source positions."""
    src_vocab, tgt_vocab = {}, {}
    source_ids, target_ids, token_ids = [], [], []
    offset = 0
    for row in train:
        if not row['sample_id'].startswith('train_'):
            raise ValueError('The lexical model only accepts training examples')
        chars = [src_vocab.setdefault(x, len(src_vocab)) for x in row['source'].split()]
        words = [tgt_vocab.setdefault(x, len(tgt_vocab)) for x in row['reference'].split()]
        if not chars or not words:
            raise ValueError('Empty training side')
        source_ids.extend(chain.from_iterable([x] * len(words) for x in chars))
        target_ids.extend(words * len(chars))
        token_ids.extend(list(range(offset, offset + len(words))) * len(chars))
        offset += len(words)
    width = len(tgt_vocab)
    pairs, edges = np.unique(np.asarray(source_ids) * width + target_ids, return_inverse=True)
    edges = edges.ravel()
    groups = np.asarray(token_ids)
    del source_ids, target_ids, token_ids
    probabilities = np.ones(len(pairs))
    for _ in range(iterations):
        weights = probabilities[edges]
        weights /= np.bincount(groups, weights=weights)[groups]
        counts = np.bincount(edges, weights=weights)
        totals = np.bincount(pairs // width, weights=counts)
        probabilities = counts / totals[pairs // width]
    source, target = list(src_vocab), list(tgt_vocab)
    return {(source[p // width], target[p % width]): float(v)
            for p, v in zip(pairs, probabilities) if v > 1e-4}


def features(source, hypotheses, table):
    """Absolute overlap rewards supported extensions, not arbitrary length."""
    words = [h['text'].split() for h in hypotheses]
    if len(words) != 5 or not all(words):
        raise ValueError('Expected five nonempty E1 hypotheses')
    overlap = [0] * len(words)
    for n in range(1, 5):
        grams = [Counter(zip(*(w[j:] for j in range(n)))) for w in words]
        for i, left in enumerate(grams):
            overlap[i] += sum(sum((left & right).values()) for right in grams)
    result = []
    for i, h in enumerate(hypotheses):
        if not math.isfinite(h['score']):
            raise ValueError('Invalid Fairseq score')
        coverage = math.fsum(math.sqrt(max(table.get((c, t), 0.) for t in words[i]))
                             for c in sorted(set(source.split())))
        result.append((h['score'] * len(words[0]), overlap[i] / (4 * len(words)), coverage))
    return result


def span(before, after):
    """Smallest contiguous change, in coordinates of the original sentence."""
    start = 0
    while start < min(len(before), len(after)) and before[start] == after[start]:
        start += 1
    end, tail = len(before), len(after)
    while end > start and tail > start and before[end-1] == after[tail-1]:
        end -= 1
        tail -= 1
    return start, end, after[start:tail]


def transfer(row, translation, limit):
    """Map V6 proposals through a unique unchanged window. Never cascade."""
    if limit == 0:
        return translation
    base, words = row['base'].split(), translation.split()
    proposals = set()
    for alt in row['alternatives']:
        if not alt['usable'] or alt['confidence'] > .25 or alt['loss'] > .15:
            continue
        bonus = .05 * alt['ratio'] if alt['support'] >= 2 else 0.
        proposals.add((bonus - alt['loss'], alt['matches'], alt['text']))
    reserved, edits = set(), []
    for _, _, candidate in sorted(proposals, reverse=True):
        lo, hi, replacement = span(base, candidate.split())
        left, right = max(0, lo-1), min(len(base), hi+1)
        window = base[left:right]
        positions = [i for i in range(len(words)) if words[i:i+len(window)] == window]
        if len(positions) != 1:
            continue
        start = positions[0] + lo - left
        end = start + hi - lo
        if reserved.intersection(range(start, end+1)):
            continue
        if any(t in words and t not in base for t in replacement):
            continue
        edits.append((start, end, replacement))
        reserved.update(range(start, end+1))
        if len(edits) == limit:
            break
    for start, end, new in sorted(edits, reverse=True):
        words[start:end] = new
    return ' '.join(words) if edits else translation


def translate(row, hypotheses, vectors, policy):
    scores = [p + policy['consensus'] * agree + policy['coverage'] * support
              for p, agree, support in vectors]
    index = max(range(len(scores)), key=scores.__getitem__)
    return transfer(row, hypotheses[index]['text'], policy['edits'])
