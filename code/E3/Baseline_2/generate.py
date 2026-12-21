"""Generate E1 and E3 candidates once per split with the original Fairseq weights."""
import argparse
import json
from pathlib import Path
from importlib.metadata import version
from types import SimpleNamespace

from common import BASE, CONFIG, INPUTS, digest, save, sources


def load_model(device):
    import sentencepiece as spm
    import torch
    from fairseq.data import Dictionary
    from fairseq.models.transformer import TransformerModel

    checkpoint = INPUTS / "checkpoint_best.pt"
    sp = spm.SentencePieceProcessor(model_file=str(INPUTS / "spm.model"))
    dictionary = Dictionary.load(str(INPUTS / "dict.shared.txt"))
    if (len(dictionary) != sp.vocab_size() or
            any(dictionary[i] != sp.id_to_piece(i) for i in range(4, len(dictionary)))):
        raise ValueError("The E1 dictionary and SentencePiece model disagree")
    # Build the same transformer_iwslt_de_en architecture as E1 Baseline 3.
    args = argparse.Namespace(
        encoder_layers=5, decoder_layers=5, encoder_embed_dim=512, decoder_embed_dim=512,
        encoder_ffn_embed_dim=1024, decoder_ffn_embed_dim=1024,
        encoder_attention_heads=2, decoder_attention_heads=2,
        dropout=0.3, attention_dropout=0.0, activation_dropout=0.3,
        encoder_layerdrop=0.0, decoder_layerdrop=0.2, share_all_embeddings=True,
    )
    task = SimpleNamespace(source_dictionary=dictionary, target_dictionary=dictionary)
    model = TransformerModel.build_model(args, task)
    with torch.serialization.safe_globals([argparse.Namespace]):
        state = torch.load(checkpoint, map_location="cpu", weights_only=True)
    model.load_state_dict(state["model"], strict=True)
    del state
    for layer in model.encoder.layers:
        layer.can_use_fastpath = False  # as in the E1 notebook
    return model.eval().to(device), dictionary, sp


def generate(split, rows, model, dictionary, sp, device, output):
    import torch
    from fairseq.data.data_utils import collate_tokens
    from fairseq.sequence_generator import SequenceGenerator

    cfg = CONFIG["decoding"]
    generator = SequenceGenerator(
        [model], dictionary, beam_size=cfg["beam"], max_len_a=cfg["max_len_a"],
        max_len_b=cfg["max_len_b"], len_penalty=cfg["len_penalty"]).to(device)
    encoded = []
    for sample, source in rows:
        pieces = sp.encode(source, out_type=str)
        ids = [dictionary.index(piece) for piece in pieces] + [dictionary.eos()]
        encoded.append((sample, torch.tensor(ids, dtype=torch.long)))
    encoded.sort(key=lambda x: -len(x[1]))
    predictions = {}
    with torch.inference_mode():
        for start in range(0, len(rows), cfg["batch_size"]):
            group = encoded[start:start + cfg["batch_size"]]
            values = [v for _, v in group]
            inputs = {
                "src_tokens": collate_tokens(values, dictionary.pad(), left_pad=True).to(device),
                "src_lengths": torch.tensor([len(v) for v in values], device=device),
            }
            result = generator.generate([model], {"net_input": inputs})
            for (sample, _), hypotheses in zip(group, result, strict=True):
                predictions[sample] = [
                    {"text": sp.decode(dictionary.string(h["tokens"].cpu()).split()),
                     "score": float(h["score"])} for h in hypotheses
                ]
            print(split, start + len(group), "/", len(rows), flush=True)
    save(output / f"{split}.json", [
        {"sample_id": key, "source": src, "hypotheses": predictions[key]} for key, src in rows
    ])


def main():
    import fairseq
    import torch
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cpu", action="store_true")
    parser.add_argument("--output", type=Path, default=BASE / "candidates")
    args = parser.parse_args()
    device = "cuda" if torch.cuda.is_available() and not args.cpu else "cpu"
    torch.manual_seed(CONFIG["decoding"]["seed"])
    torch.set_num_threads(4)
    meta = {
        "device": torch.cuda.get_device_name() if device == "cuda" else "CPU",
        "versions": {"torch": torch.__version__, "fairseq": fairseq.__version__,
                     "sentencepiece": version("sentencepiece")},
        "decoding": CONFIG["decoding"],
        "inputs": {name: digest(INPUTS / name)
                   for name in ("checkpoint_best.pt", "dict.shared.txt", "spm.model")},
    }
    path = args.output / "run.json"
    if path.exists() and json.loads(path.read_bytes()) != meta:
        raise ValueError("Change --output for a different configuration")
    save(path, meta)
    model, dictionary, sp = load_model(device)
    for split in ("dev", "test"):
        if not (args.output / f"{split}.json").exists():
            generate(split, sources(split), model, dictionary, sp, device, args.output)


if __name__ == "__main__":
    main()
