"""QLoRA training and source-only inference. Paths are relative to the repo root."""

from importlib.metadata import version
import hashlib
import json
from pathlib import Path
from tempfile import NamedTemporaryFile

import torch
from peft import LoraConfig, PeftModel, get_peft_model, prepare_model_for_kbit_training
from transformers import (AutoModelForCausalLM, AutoTokenizer, BitsAndBytesConfig,
                          DataCollatorForSeq2Seq, Trainer, TrainingArguments, set_seed)

from llm.data import encode_pair, prompt_ids


def load_base(cfg):
    if not torch.cuda.is_available():
        raise RuntimeError("E2 cần môi trường PyTorch có CUDA.")
    dtype = torch.bfloat16 if torch.cuda.is_bf16_supported(including_emulation=False) else torch.float16
    quant = BitsAndBytesConfig(load_in_4bit=True, bnb_4bit_quant_type="nf4",
                               bnb_4bit_use_double_quant=True, bnb_4bit_compute_dtype=dtype)
    model = AutoModelForCausalLM.from_pretrained(cfg["model"], revision=cfg["revision"],
                                                  quantization_config=quant, device_map={"": 0},
                                                  torch_dtype=dtype)
    tokenizer = AutoTokenizer.from_pretrained(cfg["model"], revision=cfg["revision"])
    return model, tokenizer


def train(cfg, train_rows, dev_rows, root):
    import matplotlib.pyplot as plt

    set_seed(cfg["seed"])
    settings = cfg["training"]
    run = Path(cfg["experiment_id"]) / cfg["run_id"]
    checkpoint = root / "checkpoint" / run
    logs = root / "logs" / run
    if checkpoint.exists() or logs.exists():
        raise FileExistsError("run_id đã có kết quả. Chọn run_id mới để giữ lần chạy trước.")
    base, tokenizer = load_base(cfg)
    train_data = [encode_pair(tokenizer, cfg, r) for r in train_rows]
    dev_data = [encode_pair(tokenizer, cfg, r) for r in dev_rows]
    base.config.use_cache = False
    embedding_dtype = base.get_input_embeddings().weight.dtype
    base = prepare_model_for_kbit_training(base)
    # PEFT promotes these large frozen matrices too. Keep normalization in fp32.
    base.get_input_embeddings().to(dtype=embedding_dtype)
    base.get_output_embeddings().to(dtype=embedding_dtype)
    model = get_peft_model(base, LoraConfig(task_type="CAUSAL_LM", r=settings["lora_r"],
                           lora_alpha=settings["lora_alpha"], lora_dropout=settings["lora_dropout"],
                           target_modules="all-linear"))
    bf16 = torch.cuda.is_bf16_supported(including_emulation=False)
    args = TrainingArguments(
        output_dir=str(checkpoint / "steps"), num_train_epochs=settings["epochs"],
        per_device_train_batch_size=settings["batch_size"], per_device_eval_batch_size=1,
        gradient_accumulation_steps=settings["gradient_accumulation_steps"],
        learning_rate=settings["learning_rate"], bf16=bf16, fp16=not bf16,
        gradient_checkpointing=True, prediction_loss_only=True, seed=cfg["seed"],
        eval_strategy="epoch", save_strategy="epoch", save_total_limit=2, logging_steps=5,
        logging_first_step=True, load_best_model_at_end=True, metric_for_best_model="eval_loss",
        greater_is_better=False, report_to=[], optim="paged_adamw_8bit",
    )
    trainer = Trainer(model=model, args=args, train_dataset=train_data, eval_dataset=dev_data,
                      data_collator=DataCollatorForSeq2Seq(tokenizer, pad_to_multiple_of=8))
    logs.mkdir(parents=True, exist_ok=True)
    fingerprints = {}
    for split, rows in (("train", train_rows), ("dev", dev_rows)):
        fingerprints[split] = hashlib.sha256(json.dumps(rows, ensure_ascii=False).encode()).hexdigest()
    manifest = {"configuration": cfg, "arguments": args.to_dict(), "gpu": torch.cuda.get_device_name(),
                "data_sha256": fingerprints,
                "versions": {p: version(p) for p in ("torch", "transformers", "peft", "bitsandbytes", "accelerate")},
                "counts": {"train": len(train_rows), "dev": len(dev_rows)}}
    (logs / "run.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    trainer.train()
    trainer.save_model(str(checkpoint / "adapter"))
    tokenizer.save_pretrained(checkpoint / "adapter")
    trainer.state.save_to_json(str(logs / "trainer_state.json"))
    fig, ax = plt.subplots()
    for key in ("loss", "eval_loss"):
        points = [(r["step"], r[key]) for r in trainer.state.log_history if key in r]
        if points:
            ax.plot(*zip(*points), marker=".", label=key)
    ax.set(xlabel="Training step", ylabel="Loss")
    ax.legend()
    fig.savefig(logs / "loss.png", bbox_inches="tight")
    plt.close(fig)
    return checkpoint / "adapter"


def predict(cfg, rows, root, *, split="test", target=None):
    if split not in ("dev", "test"):
        raise ValueError("Chọn dev hoặc test cho inference.")
    run = Path(cfg["experiment_id"]) / cfg["run_id"]
    adapter = Path("checkpoint") / run / "adapter"
    target = target or root / "predictions" / run / f"{split}.jsonl"
    if not (root / adapter / "adapter_config.json").is_file():
        raise FileNotFoundError(f"Thiếu adapter tại {adapter}.")
    manifest = json.loads((root / "logs" / run / "run.json").read_text(encoding="utf-8"))
    if cfg != manifest["configuration"]:
        raise ValueError("Cấu hình đã thay đổi. Khôi phục cấu hình của run từ logs trước khi sinh test.")
    set_seed(cfg["seed"])
    base, tokenizer = load_base(cfg)
    model = PeftModel.from_pretrained(base, root / adapter).eval()
    target.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(dir=target.parent, delete=False) as tmp:
        temporary = Path(tmp.name)
    try:
        with temporary.open("w", encoding="utf-8") as out, torch.inference_mode():
            for row in rows:
                tokens = prompt_ids(tokenizer, cfg["prompt"], row["source"])
                inputs = torch.tensor([tokens], device=model.device)
                output = model.generate(input_ids=inputs, attention_mask=torch.ones_like(inputs),
                                        **cfg["decoding"], pad_token_id=tokenizer.pad_token_id)
                translation = tokenizer.decode(output[0, len(tokens):], skip_special_tokens=True).strip()
                record = dict(row, prediction=translation, experiment_id=cfg["experiment_id"],
                              model_name=cfg["model"], checkpoint=adapter.as_posix())
                if isinstance(cfg.get("dataset"), dict):
                    record["dataset_version"] = cfg["dataset"]["version"]
                    record["dataset_revision"] = cfg["dataset"]["revision"]
                out.write(json.dumps(record, ensure_ascii=False) + "\n")
        temporary.replace(target)
    finally:
        temporary.unlink(missing_ok=True)
    return target
