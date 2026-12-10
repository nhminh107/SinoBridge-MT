import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import Mock

from data import encode_pair, read_split


class DataTest(unittest.TestCase):
    def test_filtered_train_ids_and_frozen_counts(self):
        with TemporaryDirectory() as folder:
            root = Path(folder)
            (root / "configs").mkdir()
            spec = {s: {"csv": f"original/{s}.csv", "expected_pairs": 2}
                    for s in ("train", "dev")}
            (root / "configs/data.json").write_text(json.dumps({"splits": spec}))
            config = {"splits": {"train": "filtered.csv", "dev": "gold.csv"}}
            train = root / "filtered.csv"
            train.write_text("sample_id,cn,vi\ntrain_000009,甲,Giáp\n", encoding="utf-8")
            self.assertEqual(read_split(root, config, "train")[0]["sample_id"], "train_000009")
            train.write_text("cn,vi\n甲,Giáp\n", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "sample_id"):
                read_split(root, config, "train")
            (root / "gold.csv").write_text("sample_id,cn,vi\ndev_000001,甲,Giáp\n", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "số cặp"):
                read_split(root, config, "dev")

    def test_loss_only_on_reference_and_eos(self):
        tokenizer = Mock(eos_token_id=9)
        tokenizer.apply_chat_template.return_value = [1, 2]
        tokenizer.encode.return_value = [3]
        cfg = {"prompt": "Dịch", "training": {"max_length": 4}}
        row = dict(source="甲", reference="Giáp", sample_id="train_000009")
        result = encode_pair(tokenizer, cfg, row)
        tokenizer.apply_chat_template.assert_called_once_with(
            [{"role": "user", "content": "Dịch\n甲"}],
            tokenize=True, add_generation_prompt=True, enable_thinking=False)
        self.assertEqual(result["input_ids"], [1, 2, 3, 9])
        self.assertEqual(result["labels"], [-100, -100, 3, 9])
        cfg["training"]["max_length"] = 3
        with self.assertRaisesRegex(ValueError, row["sample_id"]):
            encode_pair(tokenizer, cfg, row)
