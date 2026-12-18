"""Repair a single missing sound in an otherwise aligned Sino-Vietnamese span."""
from collections import Counter, defaultdict


def learn(readings, train):
    """Estimate a character's most reliable reading by sentence co-occurrence."""
    counts, matches = Counter(), defaultdict(Counter)
    for row in train:
        words = set(row['reference'].casefold().split())
        for char in set(row['source'].replace(' ', '')):
            counts[char] += 1
            matches[char].update(words.intersection(readings.get(char, ())))
    lexicon = {}
    for char, evidence in matches.items():
        best = evidence.most_common(2)
        if not best or (len(best) == 2 and best[0][1] == best[1][1]):
            continue
        word, n = best[0]
        lexicon[char] = (word, n, n / counts[char])
    return lexicon


def learn_pairs(lexicon, train):
    """Require the contiguous pronunciation of a source bigram in train."""
    seen, aligned = Counter(), Counter()
    for row in train:
        source = row['source'].replace(' ', '')
        target = row['reference'].casefold().split()
        pairs = set(zip(target, target[1:]))
        for left, right in set(zip(source, source[1:])):
            if left in lexicon and right in lexicon:
                seen[left + right] += 1
                if (lexicon[left][0], lexicon[right][0]) in pairs:
                    aligned[left + right] += 1
    return {k for k, n in aligned.items() if n >= 2 and n / seen[k] >= 0.65}


def repair(source, translation, lexicon, threshold, anchors, mode, pairs):
    """Require unique anchors and reject conflicting edits. Never cascade."""
    chars = source.replace(' ', '')
    sounds = [lexicon.get(c) for c in chars]
    words = translation.split()
    lower = [w.casefold() for w in words]
    positions = defaultdict(list)
    for j, w in enumerate(lower):
        positions[w].append(j)
    proposals = defaultdict(set)
    for i, sound in enumerate(sounds):
        if not sound:
            continue
        word, count, ratio = sound
        if count < 2 or ratio < threshold or word in positions:
            continue
        # Project from a known neighbouring syllable. An anchor has to be
        # unique in the translation, reliable on train and adjacent to the gap.
        votes = Counter()
        supported = set()
        for step in (-1, 1):
            for distance in (1, 2):
                offset = step * distance
                if not 0 <= i + offset < len(sounds):
                    break
                other = sounds[i + offset]
                if not other or other[1] < 2 or other[2] < threshold:
                    break
                hits = positions.get(other[0], [])
                if mode == 'repeat' and distance == 1 and len(hits) == 2 and hits[1] == hits[0]+1:
                    hits = [hits[0] if step == -1 else hits[1]]
                if len(hits) != 1:
                    break
                position = hits[0] - offset
                votes[position] += 1
                start = min(i, i + offset)
                if distance == 1 and chars[start:start+2] in pairs:
                    supported.add(position)
        if len(votes) != 1:
            continue
        j, strength = votes.most_common(1)[0]
        if strength >= anchors and 0 <= j < len(words):
            repeated = ((j > 0 and lower[j-1] == lower[j]) or
                        (j+1 < len(lower) and lower[j+1] == lower[j]))
            if mode == 'repeat' and not repeated:
                continue
            if mode == 'pair' and j not in supported:
                continue
            proposals[j].add(word)
    changes = []
    protected = {entry[0] for entry in sounds if entry and entry[2] >= threshold}
    for j, choices in sorted(proposals.items()):
        if len(choices) != 1 or (mode != 'repeat' and lower[j] in protected):
            continue
        new = next(iter(choices))
        changes.append(dict(index=j, before=words[j], after=new))
        words[j] = new
    return (' '.join(words) if changes else translation), changes
