import unittest

from postedit import learn, learn_pairs, repair


class PostEditTest(unittest.TestCase):
    def setUp(self):
        self.train = [
            dict(source='甲 乙', reference='a b'),
            dict(source='甲 乙 丙', reference='a b c'),
            dict(source='甲 丁', reference='a d'),
        ]
        self.lex = learn({'甲': ['a', 'x'], '乙': ['b'], '丙': ['c']}, self.train)
        self.pairs = learn_pairs(self.lex, self.train)

    def run_pair(self, source, text):
        return repair(source, text, self.lex, 0.3, 1, 'pair', self.pairs)[0]

    def test_both_directions(self):
        self.assertEqual(self.run_pair('甲 乙', 'a x'), 'a b')
        self.assertEqual(self.run_pair('甲 乙', 'x b'), 'a b')

    def test_ambiguous_and_unseen(self):
        self.assertEqual(self.run_pair('甲 乙', 'a x a'), 'a x a')
        self.assertEqual(self.run_pair('乙 甲', 'b x'), 'b x')
        self.assertEqual(self.run_pair('甲 丁', 'a x'), 'a x')
        self.assertEqual(self.run_pair('甲 乙', 'a'), 'a')
        self.assertEqual(self.run_pair('甲 乙', 'a b'), 'a b')

    def test_tied_readings_rejected(self):
        self.assertNotIn('甲', learn({'甲': ['b', 'c']}, self.train[1:]))

    def test_contradictory_positions(self):
        self.assertEqual(self.run_pair('甲 乙 甲', 'a x'), 'a x')

    def test_conflicting_replacements(self):
        lex = dict(self.lex, 丙=('c', 4, 1), 丁=('d', 4, 1))
        result, changes = repair('甲乙…丙丁', 'a x d', lex, .3, 1, 'pair', {'甲乙', '丙丁'})
        self.assertEqual((result, changes), ('a x d', []))
