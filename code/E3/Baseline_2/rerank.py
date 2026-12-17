"""Extract dictionary-backed cues on train and rescore complete Fairseq hypotheses."""
from collections import Counter, defaultdict
from math import isfinite
import unicodedata


def words(text):
    return tuple(unicodedata.normalize("NFC", text).casefold().split())


def source_key(text):
    # SN08 separates Chinese characters with spaces. Only compact the lookup key.
    return "".join(text.split())


def resources(knowledge, config):
    readings, terms = defaultdict(set), defaultdict(set)
    for char, item in knowledge.items():
        if len(char) != 1:
            continue
        for value in item.get("pronunciation_lookup", {}).get("pronunciations", []):
            if isinstance(value, str) and len(words(value)) == 1:
                readings[char].add(words(value)[0])
                terms[char].add(words(value))
        for entry in item.get("lexical_retrieval", {}).get("entries", []):
            target = entry.get("target_term")
            if isinstance(target, str) and float(entry.get("confidence") or 0) >= config["min_confidence"]:
                candidate = words(target)
                if 1 <= len(candidate) <= config["max_target_words"]:
                    terms[char].add(candidate)
    if not readings or not terms:
        raise ValueError("Expected pronunciation_lookup and lexical_retrieval in knowledge.json")
    return readings, terms


def ngrams(tokens, size):
    return {tokens[i:i + size] for i in range(len(tokens) - size + 1)}


def fit(knowledge, train, config):
    """Count a cue at most once per aligned pair, without using dev or test."""
    readings, terms = resources(knowledge, config)
    total, counts = Counter(), defaultdict(Counter)
    for row in train:
        if not row["sample_id"].startswith("train_"):
            raise ValueError("Only train pairs are allowed for building cues")
        source, tokens = source_key(row["source"]), words(row["reference"])
        pairs = ngrams(tokens, 2)
        targets = set().union(*(ngrams(tokens, n) for n in range(1, config["max_target_words"] + 1)))
        for char in set(source):
            if char in terms:
                total[char] += 1
                counts[char].update(terms[char] & targets)
        for key in ngrams(source, 2):
            first, second = key
            if first in readings and second in readings:
                total[key] += 1
                counts[key].update((a, b) for a, b in pairs if a in readings[first] and b in readings[second])

    cues = {}
    for key in sorted(counts):
        top = counts[key].most_common(2)
        if not top or (len(top) > 1 and top[0][1] == top[1][1]):
            continue
        tokens, hits = top[0]
        if hits >= config["min_support"] and hits / total[key] >= config["min_ratio"]:
            cues[key] = {"target": " ".join(tokens), "hits": hits, "total": total[key]}
    return cues


def lookup(source, cues):
    """Prefer adjacent readings. Do not reward a repeated target multiple times."""
    source = source_key(source)
    weights = {}
    pos = 0
    while pos < len(source):
        key = source[pos:pos + 2]
        if key not in cues:
            key = source[pos]
        if key in cues:
            cue = cues[key]
            target = words(cue["target"])
            weight = len(key) * cue["hits"] / cue["total"]
            weights[target] = max(weight, weights.get(target, 0))
        pos += len(key)
    return weights


def features(source, candidates, cues):
    weights = lookup(source, cues)
    total = sum(weights.values())
    scores = []
    for candidate in candidates:
        tokens = words(candidate["text"])
        matches = {n: ngrams(tokens, n) for n in {len(t) for t in weights}}
        covered = sum(w for t, w in weights.items() if t in matches[len(t)])
        scores.append(covered / total if total else 0.0)
    return scores, len(weights)


def choose(candidates, scores, strength):
    if not candidates or len(candidates) != len(scores) or not isfinite(strength) or strength < 0:
        raise ValueError("Invalid hypothesis set or lambda")
    combined = [item["score"] + strength * k for item, k in zip(candidates, scores)]
    if not all(map(isfinite, combined)):
        raise ValueError("Non-finite score")
    return max(range(len(combined)), key=combined.__getitem__)
