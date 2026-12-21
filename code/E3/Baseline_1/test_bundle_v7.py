"""Check the exact notebook users import, including its generated beam adapter."""
import ast
import json
from pathlib import Path
import tempfile
import unittest

from bundle_v7 import HERE, build_v7


class NotebookTests(unittest.TestCase):
    def test_reproducible_notebook(self):
        with tempfile.TemporaryDirectory() as temp:
            target = Path(temp) / 'notebook.ipynb'
            build_v7(target)
            self.assertEqual(target.read_bytes(), (HERE / 'E3_Baseline_1_V7.ipynb').read_bytes())
            doc = json.loads(target.read_bytes())
        source = [''.join(c['source']) for c in doc['cells']]
        self.assertTrue(all(not c.get('outputs') for c in doc['cells']))
        self.assertNotRegex(''.join(source), r'hf_[A-Za-z0-9]{15,}|/Users/')
        files = ast.literal_eval(ast.parse(source[3]).body[0].value)
        for name in files:
            path = Path(name)
            self.assertIn(path.parts[0], ('code', 'configs'))
            self.assertNotIn('..', path.parts)
            self.assertIn(path.suffix, ('.py', '.txt', '.json'))
        beam = files['code/E3/Baseline_1/generate.py']
        self.assertIn('for h in top]', beam)
        self.assertIn("WORK / 'beams'", beam)
        self.assertIn('batch = 16', beam)
        self.assertIn('v7lock = digest(', source[11])
        self.assertLess(source[13].index('!= v7lock'), source[13].index("restore('test')"))
        self.assertIn('len(table)==9', source[15])
