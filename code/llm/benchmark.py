"""Generate zero-shot predictions from frozen base models. No PEFT adapter."""
from hashlib import sha256
from importlib.metadata import version
import json
import time

import torch
from transformers import AutoConfig, AutoModelForCausalLM, AutoTokenizer, set_seed

from llm.data import prompt_ids
from llm.experiment import load_base


def load_prequantized(cfg):
    spec = dict(revision=cfg["revision"], trust_remote_code=False)
    config = AutoConfig.from_pretrained(cfg["model"], **spec)
    quant = config.quantization_config
    if quant["bnb_4bit_quant_type"] != "nf4" or not quant["bnb_4bit_use_double_quant"]:
        raise ValueError("Expected double-quantized NF4 weights")
    dtype = torch.bfloat16 if torch.cuda.is_bf16_supported(including_emulation=False) else torch.float16
    quant["bnb_4bit_compute_dtype"] = str(dtype).split(".")[-1]
    tokenizer = AutoTokenizer.from_pretrained(cfg["model"], **spec)
    model = AutoModelForCausalLM.from_pretrained(
        cfg["model"], config=config, **spec, device_map={"": 0}, torch_dtype=dtype, use_safetensors=True)
    if config.model_type == "gemma2":
        eos = model.generation_config.eos_token_id
        turn_end = tokenizer.convert_tokens_to_ids("<end_of_turn>")
        if turn_end in (None, tokenizer.unk_token_id):
            raise ValueError("Missing Gemma end-of-turn token")
        model.generation_config.eos_token_id = sorted(set(eos if isinstance(eos, list) else [eos]) | {turn_end})
    return model, tokenizer


def generate(cfg, rows, output, raw, settings):
    name = cfg["run_id"]
    log = output / "logs" / cfg["experiment_id"] / name / "run.json"
    if log.exists() or raw.exists():
        raise FileExistsError(name)
    if any(set(row) != {"sample_id", "source"} for row in rows):
        raise ValueError("Expected only IDs and sources")
    digest = sha256(json.dumps(rows, ensure_ascii=False, separators=(",", ":")).encode()).hexdigest()
    if digest != settings["input_sha256"]:
        raise ValueError("Source or ID differs from the published SN08 v1 benchmark")
    set_seed(cfg["seed"])
    prequantized = settings["runs"][name]["prequantized"]
    model, tokenizer = load_prequantized(cfg) if prequantized else load_base(cfg)
    model.eval()
    if (not model.is_loaded_in_4bit or getattr(model, "peft_config", None)
            or any("lora_" in key for key, _ in model.named_parameters())):
        raise ValueError("Expected a 4-bit base model without adapters")
    tokenizer.padding_side = "left"
    if tokenizer.pad_token_id is None:
        tokenizer.pad_token = tokenizer.eos_token

    def encode(source):
        if not prequantized:
            return prompt_ids(tokenizer, cfg["prompt"], source)
        return tokenizer.apply_chat_template(
            [{"role": "user", "content": cfg["prompt"] + "\n" + source}],
            tokenize=True, add_generation_prompt=True)

    prompts = [encode(row["source"]) for row in rows]
    order = sorted(range(len(rows)), key=lambda i: len(prompts[i]))
    translations = [None] * len(rows)
    batch_size = settings["batch_size"]
    started = time.monotonic()
    with torch.inference_mode():
        for start in range(0, len(order), batch_size):
            indices = order[start:start + batch_size]
            batch = tokenizer.pad({"input_ids": [prompts[i] for i in indices]},
                                  padding=True, return_attention_mask=True, return_tensors="pt").to(model.device)
            ids = model.generate(input_ids=batch.input_ids, attention_mask=batch.attention_mask,
                                 **cfg["decoding"], pad_token_id=tokenizer.pad_token_id)
            for i, tokens in zip(indices, ids[:, batch.input_ids.shape[1]:], strict=True):
                translations[i] = tokenizer.decode(tokens, skip_special_tokens=True).strip()
            print(name, start + len(indices), "/", len(rows))
    elapsed = time.monotonic() - started
    checkpoint = cfg["model"] + "@" + cfg["revision"]
    raw.parent.mkdir(parents=True, exist_ok=True)
    with raw.open("x", encoding="utf-8", newline="\n") as stream:
        for row, text in zip(rows, translations, strict=True):
            record = dict(row, prediction=text, experiment_id=cfg["experiment_id"],
                          model_name=cfg["model"], checkpoint=checkpoint,
                          dataset_version=cfg["dataset"]["version"], dataset_revision=cfg["dataset"]["revision"])
            stream.write(json.dumps(record, ensure_ascii=False) + "\n")
    report = {
        "configuration": cfg, "mode": "zero-shot", "adapter": None, "checkpoint": checkpoint,
        "batch_size": batch_size, "eos_token_id": model.generation_config.eos_token_id,
        "input_sha256": digest, "test_count": len(rows), "generation_seconds": elapsed,
        "gpu": torch.cuda.get_device_name(), "quantization": "NF4 double quant",
        "compute_dtype": str(model.dtype), "predictions_sha256": sha256(raw.read_bytes()).hexdigest(),
        "versions": {p: version(p) for p in ("torch", "transformers", "bitsandbytes", "accelerate")},
        "empty": sum(not s for s in translations), "multiline": sum(len(s.splitlines()) > 1 for s in translations),
    }
    if not prequantized:
        report["enable_thinking"] = False
    log.parent.mkdir(parents=True, exist_ok=True)
    log.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
