import csv
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from zipfile import ZipFile

from export_handoff import (EXPERIMENT, FIELDS, LABELS, METRICS, PREDICTIONS,
                            RUN, digest, export)


class HandoffTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.dest = self.root / 'private'
        research = self.root / 'metrics' / EXPERIMENT / 'baseline_1_research'
        research.mkdir(parents=True)
        lock = b'{"chosen": "v6"}'
        (research / 'dev_selection.json').write_bytes(lock)
        (research / 'test_comparison.json').write_text(json.dumps(
            dict(locked_choice='v6', lock_sha256=digest(lock))))
        (self.root / 'run.json').write_text(json.dumps(dict(dev_lock=digest(lock))))
        self.rows = [dict(sample_id=f'test_{i:06d}', experiment_id=EXPERIMENT,
                          run_id='baseline_1_v6', source='漢', reference='Hán',
                          prediction=f'Từ, {i}') for i in range(1, 511)]

    def prepare(self):
        payload = ''.join(json.dumps(row) + '\n' for row in self.rows).encode()
        for group in ('metrics', 'predictions'):
            (self.root / group / EXPERIMENT / 'baseline_1_v6').mkdir(exist_ok=True, parents=True)
        (self.root / 'predictions' / EXPERIMENT / 'baseline_1_v6/test.jsonl').write_bytes(payload)
        (self.root / 'metrics' / EXPERIMENT / 'baseline_1_v6/test.json').write_text(json.dumps(
            dict(experiment_id=EXPERIMENT, run_id='baseline_1_v6', split='test',
                 sample_count=510, blank_predictions=0, predictions=dict(sha256=digest(payload)))))
        export(self.root, self.dest)

    def test_export_preserves_translations_and_annotations(self):
        self.prepare()
        payload = (self.dest / PREDICTIONS).read_bytes()
        result = json.loads((self.dest / METRICS).read_bytes())
        self.assertEqual(result['predictions'], dict(path=PREDICTIONS.as_posix(), sha256=digest(payload)))
        self.assertEqual(list(map(json.loads, payload.splitlines())), [dict(r, run_id=RUN) for r in self.rows])
        sheet = self.dest / 'review.csv'
        with sheet.open(encoding='utf8', newline='') as f:
            rows = list(csv.DictReader(f))
        self.assertEqual([r['sample_id'] for r in rows], [r['sample_id'] for r in self.rows[:100]])
        self.assertTrue(all(r[label] == '' for r in rows for label in LABELS))
        rows[0][LABELS[0]] = '1'
        with sheet.open('w', encoding='utf8', newline='') as f:
            writer = csv.DictWriter(f, fieldnames=FIELDS + LABELS)
            writer.writeheader()
            writer.writerows(rows)
        annotated = sheet.read_bytes()
        export(self.root, self.dest)
        with ZipFile(self.dest / 'Baseline_1_review_private.zip') as z:
            self.assertEqual(set(z.namelist()), {PREDICTIONS.as_posix(), 'review.csv'})
            self.assertEqual(z.read('review.csv'), annotated)
            self.assertEqual(z.read(PREDICTIONS.as_posix()), payload)

    def test_rejects_different_lock(self):
        (self.root / 'run.json').write_text('{"dev_lock":"wrong"}')
        with self.assertRaisesRegex(ValueError, 'locked V6'):
            self.prepare()

    def test_rejects_wrong_order(self):
        self.rows.reverse()
        with self.assertRaisesRegex(ValueError, 'record 1'):
            self.prepare()
