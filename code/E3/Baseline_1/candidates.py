"""Knowledge-backed entity, phrase and single-syllable edits on E1 top-1."""
from collections import Counter, defaultdict
from dataclasses import dataclass
import json
import os
from pathlib import Path

from generate import V1, checked
from postedit import learn, repair

SURNAMES = set('阮陳黎李鄭吳范潘武黃趙張楊丁杜胡莫高劉王鄧何陶馮林裴馬朱徐唐')
ENDINGS = set('宗祖帝王侯公府州郡縣城鎮江山寺宮殿使郎將軍卿')


def entity(key):
    return key[0] in SURNAMES or key[-1] in ENDINGS


def fit(readings, train):
    """Look up contiguous, pronunciation-compatible translations in train only."""
    total = Counter()
    aligned = defaultdict(Counter)
    for row in train:
        if not row['sample_id'].startswith('train_'):
            raise ValueError('Expected train examples only')
        src = ''.join(row['source'].split())
        tgt = row['reference'].casefold().split()
        indices = defaultdict(list)
        for j, word in enumerate(tgt):
            indices[word].append(j)
        seen = set()
        for i, char in enumerate(src):
            for n in range(2, min(4, len(src) - i) + 1):
                key = src[i:i+n]
                if key in seen:
                    continue
                seen.add(key)
                total[key] += 1
                matches = set()
                for word in readings.get(char, ()):
                    for j in indices.get(word, ()):
                        if j+n <= len(tgt) and all(tgt[j+k] in readings.get(key[k], ())
                                                   for k in range(1, n)):
                            matches.add(tuple(tgt[j:j+n]))
                aligned[key].update(matches)
    terms = {}
    for key, counts in aligned.items():
        best = counts.most_common(2)
        if best and (len(best) == 1 or best[0][1] > best[1][1]):
            words, hits = best[0]
            terms[key] = (words, hits, hits / total[key])
    return learn(readings, train), terms


def build():
    data = checked(Path(os.environ['SN08_DATASET_ROOT']) / 'knowledge.json')
    readings = {c: {x.casefold() for x in d['pronunciation_lookup']['pronunciations']
                    if len(x.split()) == 1} for c, d in json.loads(data.read_bytes()).items()}
    with checked(V1 / 'train.jsonl').open(encoding='utf8') as stream:
        return fit(readings, list(map(json.loads, stream)))


@dataclass(frozen=True)
class Candidate:
    text: str
    kind: str
    support: int
    ratio: float
    length: int
    matches: int
    insertion: bool = False

    @property
    def priority(self):
        return (self.matches, self.ratio, self.support, not self.insertion)


def variants(words, target):
    """One replacement or insertion, or two replacements in a four-word span."""
    n = len(target)
    if any(words[j:j+n] == target for j in range(len(words)-n+1)):
        return
    for size in (n, n-1):
        for j in range(len(words)-size+1):
            old = words[j:j+size]
            if size == n:
                matches = sum(x == y for x, y in zip(target, old))
                if matches < max(1, n - (2 if n == 4 else 1)):
                    continue
            else:
                if not any(target[:k]+target[k+1:] == old for k in range(n)):
                    continue
                matches = size
            # Short spans need an unambiguous anchor in the current translation.
            if not any(words.count(w) == 1 for w in old if w in target):
                continue
            if any(w in words[:j]+words[j+size:] for w in target if w not in old):
                continue
            yield ' '.join(words[:j]+target+words[j+size:]), matches, size < n


def propose(src, text, table):
    sounds, terms = table
    chars = ''.join(src.split())
    words = tuple(text.split())
    result = set()
    for i in range(len(chars)):
        for n in range(2, min(4, len(chars)-i)+1):
            key = chars[i:i+n]
            named = entity(key)
            if key in terms:
                target, hits, ratio = terms[key]
            elif named and n <= 3 and all(c in sounds for c in key):
                entries = [sounds[c] for c in key]
                if min(e[1] for e in entries) < 2 or min(e[2] for e in entries) < .45:
                    continue
                target = tuple(e[0] for e in entries)
                hits, ratio = 0, min(e[2] for e in entries)
            else:
                continue
            if ratio < .3 or (hits < 2 and not named):
                continue
            for alt, matches, insert in variants(words, target):
                result.add(Candidate(alt, 'entity' if named else 'phrase',
                                     hits, ratio, n, matches, insert))
    # V5 explores a broader set of V1-like replacements, scored individually.
    _, edits = repair(src, text, sounds, .25, 1, 'plain', set())
    for edit in edits:
        changed = list(words)
        changed[edit['index']] = edit['after']
        result.add(Candidate(' '.join(changed), 'single', 0, 0., 1, 0))
    return sorted(result, key=lambda c: (c.text, c.kind, c.priority, c.length))
