import unittest
from consensus import features, lexical_table, transfer, translate


def candidate(text, confidence=.1):
    return dict(text=text, confidence=confidence, loss=.01, matches=1,
                support=4, ratio=.75, usable=True)


class ConsensusTests(unittest.TestCase):
    def test_fit_train_only(self):
        rows = [dict(sample_id='train_1', source='李', reference='lý'),
                dict(sample_id='train_2', source='明', reference='minh')]
        self.assertEqual(lexical_table(rows), {('李','lý'):1., ('明','minh'):1.})
        with self.assertRaises(ValueError):
            lexical_table([dict(rows[0], sample_id='dev_1')])

    def test_independent_edits(self):
        row = dict(base='a b c d e f', alternatives=[candidate('a x c d e f'), candidate('a b c d y f')])
        self.assertEqual(transfer(row, 'a b c d e f g', 3), 'a x c d y f g')
        self.assertEqual(transfer(row, 'a b c d e f g', 0), 'a b c d e f g')
        self.assertEqual(transfer(row, 'a b c a b c', 3), 'a b c a b c')
        self.assertEqual(transfer(row, 'a b c d e f', 1).split().count('x') +
                         transfer(row, 'a b c d e f', 1).split().count('y'), 1)

    def test_insertion_and_confidence(self):
        row = dict(base='a c', alternatives=[candidate('a b c')])
        self.assertEqual(transfer(row, 'a c d', 3), 'a b c d')
        row['alternatives'][0]['confidence'] = .9
        self.assertEqual(transfer(row, 'a c d', 3), 'a c d')

    def test_consensus(self):
        h = [dict(text=t, score=-1) for t in ['a','b c','b c','b d','b c']]
        v = features('李', h, {})
        self.assertEqual(translate({}, h, v, dict(consensus=1, coverage=0, edits=0)), 'b c')
        with self.assertRaises(ValueError):
            features('李', h[:-1], {})
