import unittest
from rerank import choose, features, fit, lookup

OPT = dict(min_confidence=0.8, min_support=2, min_ratio=0.35, max_target_words=3)


def item(sounds, entries):
    return {"pronunciation_lookup": {"pronunciations": sounds},
            "lexical_retrieval": {"entries": [{"target_term": t, "confidence": c} for t, c in entries]}}


def train(*pairs):
    return [dict(sample_id=f"train_{i:06d}", source=x, reference=y)
            for i, (x, y) in enumerate(pairs, 1)]


class Reranking(unittest.TestCase):
    def setUp(self):
        self.knowledge = {"甲": item(["giáp"], [("người", 0.9), ("sai", 0.3)]),
                          "乙": item(["ất"], [])}

    def test_training_only(self):
        with self.assertRaises(ValueError):
            fit(self.knowledge, [dict(sample_id="dev_000001", source="甲", reference="sai")], OPT)

    def test_support_confidence_and_ties(self):
        self.assertFalse(fit(self.knowledge, train(("甲", "sai"), ("甲", "sai")), OPT))
        self.assertFalse(fit(self.knowledge, train(("甲", "người người")), OPT))
        self.assertFalse(fit(self.knowledge, train(*[("甲", "người giáp")] * 2), OPT))
        data = train(*[("甲", "người")] * 2, *[("甲", "x")] * 4)
        self.assertFalse(fit(self.knowledge, data, OPT))

    def test_pair_takes_priority_and_requires_whole_words(self):
        cues = fit(self.knowledge, train(("甲乙", "Giáp Ất"), ("甲乙", "giáp ất")), OPT)
        self.assertEqual(lookup("甲乙甲乙", cues), {("giáp", "ất"): 2.0})
        candidates = [dict(text="giáp ấtx", score=-0.8), dict(text="GIÁP  ẤT", score=-0.9)]
        scores, size = features("甲乙", candidates, cues)
        self.assertEqual((scores, size), ([0, 1], 1))
        self.assertEqual(choose(candidates, scores, 0), 0)
        self.assertEqual(choose(candidates, scores, 0.2), 1)

    def test_no_knowledge_and_ties_keep_top_one(self):
        items = [dict(text="a", score=-1), dict(text="b", score=-1)]
        scores, size = features("甲", items, {})
        self.assertEqual(size, 0)
        self.assertEqual(choose(items, scores, 0.5), 0)
        self.assertEqual(choose(items, [1, 1], 1), 0)

    def test_spaced_characters_in_sn08(self):
        rows = train(("甲 乙", "giáp ất"), ("甲 乙", "giáp ất"))
        cues = fit(self.knowledge, rows, OPT)
        self.assertEqual(lookup("甲 乙", cues), {("giáp", "ất"): 2.0})
        self.assertEqual(rows[0]["source"], "甲 乙")

    def test_invalid_scores(self):
        with self.assertRaises(ValueError):
            choose([dict(text="a", score=float("nan"))], [1], 0.2)
        with self.assertRaises(ValueError):
            choose([], [], 0)


if __name__ == "__main__":
    unittest.main()
