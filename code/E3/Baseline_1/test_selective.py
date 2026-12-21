import unittest

from experiment_v8 import NAME, accepted, select


class SelectiveTests(unittest.TestCase):
    def setUp(self):
        self.items = {
            'a': dict(knowledge=False, added=1, removed=2, coverage=0.2),
            'b': dict(knowledge=False, added=.7, removed=0, coverage=-.2),
            'c': dict(knowledge=True, added=.2, removed=0, coverage=0),
        }

    def test_priority_and_cap(self):
        self.assertEqual(accepted(self.items, dict(cap=2, penalty=0)), {'a', 'c'})
        self.assertEqual(accepted(self.items, dict(cap=2, penalty=.5)), {'b', 'c'})
        self.assertEqual(accepted({}, dict(cap=150, penalty=0)), set())

    def test_coverage_control_and_stable_ties(self):
        self.assertEqual(accepted(self.items, dict(positive_coverage=True)), {'a', 'c'})
        self.items['b'] = self.items['a'].copy()
        reversed_items = dict(reversed(list(self.items.items())))
        self.assertEqual(accepted(reversed_items, dict(cap=2, penalty=0)), {'a', 'c'})

    def test_require_both_metrics(self):
        trials = [dict(policy=dict(cap=n, penalty=0), changed=n, sacrebleu=b, chrfpp=c)
                  for n,b,c in [(100,38,54.8), (125,36.8,56), (150,36.97,54.99), (175,37.01,55)]]
        choice = select(trials, dict(sacrebleu=37, chrfpp=55))
        self.assertEqual(choice[NAME]['cap'], 150)
        self.assertEqual(choice[NAME+'_strict']['cap'], 175)
        self.assertEqual(choice[NAME+'_100']['cap'], 100)
