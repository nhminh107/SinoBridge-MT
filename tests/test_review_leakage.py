import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "code/preprocessing"))
import dataset


class ReviewLeakageTest(TestCase):
    def setUp(self):
        self.rows = {
            "train": [{"sample_id": "train_000001", "source": "甲", "reference": "Một"}],
            "dev": [{"sample_id": "dev_000001", "source": "乙 二", "reference": "Mùa xuân"}],
            "test": [{"sample_id": "test_000001", "source": "丙 三", "reference": "Mùa thu"}],
        }

    def test_rejects_a_fix_that_introduces_a_held_out_side(self):
        for split, side, text in (
            ("dev", "source", " 乙   二 "),
            ("dev", "reference", "Mu\u0300a xuân"),
            ("test", "source", "丙 三"),
            ("test", "reference", "Mu\u0300a   thu"),
        ):
            with self.subTest(split=split, side=side):
                decision = {"train_000001": {"status": "FIX", side: text}}
                with self.assertRaisesRegex(ValueError, rf"train_000001.*{side}.*{split}"):
                    dataset.prepare_train(self.rows, decision)

    def test_allows_safe_fix_and_keeps_original_id(self):
        cleaned, changes = dataset.prepare_train(
            self.rows, {"train_000001": {"status": "FIX", "reference": " Một   ngày "}},
        )
        self.assertEqual(cleaned, [{"sample_id": "train_000001", "source": "甲", "reference": "Một ngày"}])
        self.assertEqual(changes, [{"sample_id": "train_000001", "action": "review_fix"}])

    def test_blocked_review_does_not_publish_a_version(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            review = root / "review.csv"
            review.write_text(
                "sample_id,status,notes,reference\ntrain_000001,FIX,reviewed,Mùa thu\n",
                encoding="utf-8",
            )
            with patch.object(dataset, "ROOT", root):
                with self.assertRaisesRegex(ValueError, r"train_000001.*reference.*test"):
                    dataset.export_corpus(self.rows, {}, "v2", review)
            self.assertFalse((root / "artifacts/processed/shared/v2").exists())
