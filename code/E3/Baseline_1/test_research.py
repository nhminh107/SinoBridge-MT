import unittest

from candidates import entity, fit, variants, propose
from confidence import compare
from research import choose, grid


class ResearchTests(unittest.TestCase):
    def test_knowledge_and_order(self):
        readings = {'李': {'lý', 'lí'}, '明': {'minh'}}
        train = [dict(sample_id=f'train_{i}', source='李 明', reference=ref)
                 for i, ref in enumerate(['lý minh', 'lý minh', 'minh lý'])]
        table = fit(readings, train)
        self.assertEqual(table[1]['李明'], (('lý', 'minh'), 2, 2/3))
        self.assertTrue(entity('李明'))
        self.assertTrue(entity('京城'))
        self.assertFalse(entity('今日'))
        candidates = propose('李 明', 'lý đức', table)
        self.assertTrue(any(c.text == 'lý minh' and c.kind == 'entity' for c in candidates))
        self.assertFalse(fit({'李': {'lí'}}, train)[1])

    def test_train_only(self):
        with self.assertRaises(ValueError):
            fit({}, [dict(sample_id='dev_000001')])

    def test_variable_length(self):
        term = ('a', 'b', 'c')
        self.assertIn(('x a b c', 2, True), list(variants(('x','a','c'), term)))
        self.assertIn(('a b c', 2, False), list(variants(('a','f','c'), term)))
        self.assertEqual(list(variants(term, term)), [])
        self.assertEqual(list(variants(('x','y','z'), term)), [])

    def test_teacher_forcing(self):
        original = ([1, 2, 3], [-1., -2., -3.])
        self.assertIsNone(compare(original, original))
        result = compare(original, ([1, 3], [-1., -4.]))
        self.assertAlmostEqual(result['confidence'], 0.1353352832)
        self.assertAlmostEqual(result['loss'], .5)

    def test_confidence_and_fusion(self):
        self.assertEqual(len(list(grid())), 34)
        row = dict(base='before', alternatives=[
            dict(usable=True, kind='entity', matches=1, text='after',
                 confidence=.45, loss=.04, support=5, ratio=.8)])
        rule = dict(version='v6', confidence=.55, loss=.075)
        self.assertEqual(choose(row, rule), 'after')
        for change in [dict(version='v5'), dict(confidence=.1), dict(loss=.02)]:
            self.assertEqual(choose(row, rule | change), 'before')
        row['alternatives'][0]['usable'] = False
        self.assertEqual(choose(row, rule), 'before')
