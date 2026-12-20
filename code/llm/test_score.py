"""CPU tests with fabricated examples. Run with unittest discover -s code/llm."""
import json
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from llm.score import join_predictions
from llm.workflow import benchmarks, finetune


class ExportTest(unittest.TestCase):
    def setUp(self):
        self.cfg = finetune()
        self.gold = [dict(sample_id=str(i), source=f"source {i}", reference=f"ref {i}") for i in range(2)]
        self.rows = [
            dict(sample_id=r["sample_id"], source=r["source"], prediction="dòng 1\ndòng 2",
                 experiment_id=self.cfg["experiment_id"], model_name=self.cfg["model"],
                 checkpoint=f"checkpoint/e2_llm/{self.cfg['run_id']}/adapter",
                 dataset_version=self.cfg["dataset"]["version"], dataset_revision=self.cfg["dataset"]["revision"])
            for r in self.gold
        ]

    def export(self, rows):
        raw = b"\n".join(json.dumps(r).encode() for r in rows)
        return join_predictions(raw, self.gold, self.cfg)

    def test_join_by_id_and_preserve_original_order(self):
        payload, changed = self.export(reversed(self.rows))
        output = [json.loads(line) for line in payload.splitlines()]
        self.assertEqual([r["reference"] for r in output], ["ref 0", "ref 1"])
        self.assertEqual(output[0]["prediction"], "dòng 1 dòng 2")
        self.assertEqual(set(changed), {"0", "1"})
        self.assertNotIn("reference", self.rows[0])

    def test_incomplete_or_invalid_predictions(self):
        for rows in (self.rows[:1], self.rows + self.rows[:1]):
            with self.assertRaises(ValueError):
                self.export(rows)
        for field in ("sample_id", "source", "reference", "model_name", "checkpoint",
                      "experiment_id", "dataset_revision", "dataset_version"):
            with self.subTest(field=field), self.assertRaises(ValueError):
                self.export([dict(self.rows[0], **{field: "wrong"}), self.rows[1]])

    def test_base_runs_and_smoke_are_separate(self):
        base = benchmarks()
        self.assertEqual(len(base), 3)
        for cfg in base.values():
            self.assertNotIn("training", cfg)
            self.assertEqual(cfg["splits"], {"test": "test.cn"})
            for key in ("dataset", "prompt", "decoding", "seed"):
                self.assertEqual(cfg[key], self.cfg[key])
        self.assertEqual(base["qwen3_8b_zero_shot_01"]["revision"], self.cfg["revision"])
        self.assertNotEqual(finetune(True)["run_id"], self.cfg["run_id"])
        self.assertEqual(finetune()["training"]["epochs"], 2)
