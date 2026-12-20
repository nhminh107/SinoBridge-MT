import csv
import io
import json
from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import app
import review


class ReviewTest(unittest.TestCase):
    def test_alignment_and_run_isolation(self):
        row = dict(sample_id="a", source="源", reference="nguồn", prediction="",
                   experiment_id="e1", model_name="mock", checkpoint="one")
        second = dict(row, sample_id="b")
        e2 = [dict(r, experiment_id="e2") for r in (second, row)]
        def load(left, right):
            return review.align([("e1", review.export(left, "jsonl")),
                                 ("e2", review.export(right, "jsonl"))])

        self.assertEqual(load([row, second], e2)["e2"]["a"]["source"], row["source"])
        for bad in ([e2[0]], [e2[0], e2[0]], [e2[0], dict(e2[1], reference="khác")]):
            with self.assertRaises(ValueError):
                load([row, second], bad)
        with TemporaryDirectory() as folder:
            path = Path(folder) / "progress.sqlite3"
            with closing(review.open_progress(path)) as db:
                review.save(db, "hai", row, ["OMISSION", "OTHER"], "dòng 1,\ndòng 2")
                with self.assertRaises(ValueError):
                    review.save(db, "hai", row, ["CORRECT", "OTHER"], "")
            with closing(review.open_progress(path)) as db:
                saved = review.reviews_for(db, "hai")
                labels, notes = saved[review.record_key(row)]
                self.assertFalse(review.reviews_for(db, "other"))
                self.assertNotIn(review.record_key(dict(row, checkpoint="two")), saved)
            annotated = dict(row, labels=labels, notes=notes, annotator="hai")
            self.assertEqual(json.loads(review.export([annotated], "jsonl")), annotated)
            exported = list(csv.DictReader(io.StringIO(review.export([annotated], "csv").decode("utf-8-sig"))))
            self.assertEqual(exported[0]["notes"], notes)
            self.assertEqual(exported[0]["labels"], "OMISSION;OTHER")

    def test_api_reads_existing_reviews_and_exports_current_model(self):
        data = app.open_dataset({})
        first, second = data["samples"][0]["rows"]
        with TemporaryDirectory() as folder:
            path = Path(folder) / "progress.sqlite3"
            with closing(review.open_progress(path)) as db:
                review.save(db, "hai", first, ["CORRECT"], "nhãn cũ")
            app.api("/api/save", {"reviewer": "hai", "row": second,
                                  "labels": ["OMISSION"], "notes": "thiếu ý"}, path)
            saved = app.api("/api/reviews", {"reviewer": "hai"}, path)
            self.assertEqual(saved[first["key"]], (["CORRECT"], "nhãn cũ"))
            self.assertEqual(saved[second["key"]], (["OMISSION"], "thiếu ý"))
            result = app.api("/api/export", {"reviewer": "hai", "rows": [second],
                                              "format": "jsonl"}, path)
            exported = json.loads(result["text"])
            self.assertEqual(exported["experiment_id"], "e2_llm")
            self.assertNotIn("key", exported)
            self.assertEqual(exported["notes"], "thiếu ý")
