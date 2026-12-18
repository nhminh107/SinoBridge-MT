"""Generate only the first Fairseq translation per source. No target files."""
import json
import hashlib
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
V1 = ROOT / 'artifacts/processed/shared/v1'
WORK = ROOT / 'artifacts/e3_an'
CFG = json.loads((HERE / 'config.json').read_bytes())


def checked(path):
    with path.open('rb') as f:
        digest = hashlib.sha256()
        for block in iter(lambda: f.read(1048576), b''):
            digest.update(block)
    if digest.hexdigest() != CFG['sha256'][path.name]:
        raise ValueError(f'Unexpected input: {path}')
    return path


def sources(split):
    def lines(ext):
        return checked(V1 / f'{split}.{ext}').read_text(encoding='utf8').splitlines()
    return list(zip(lines('ids'), lines('cn'), strict=True))


def load_model():
    import argparse
    from types import SimpleNamespace
    import torch
    import sentencepiece as spm
    from fairseq.models.transformer import TransformerModel
    from fairseq.data import Dictionary

    torch.set_num_threads(4)
    torch.manual_seed(42)
    base = WORK / 'e1'
    vocab = Dictionary.load(str(checked(base / 'dict.shared.txt')))
    sp = spm.SentencePieceProcessor(model_file=str(checked(base / 'spm.model')))
    if len(vocab) != sp.vocab_size() or any(
            vocab[i] != sp.id_to_piece(i) for i in range(4, len(vocab))):
        raise ValueError('Vocabulary mismatch')
    task = SimpleNamespace(source_dictionary=vocab, target_dictionary=vocab)
    with torch.serialization.safe_globals([argparse.Namespace]):
        state = torch.load(checked(base / 'checkpoint_best.pt'), weights_only=True,
                           map_location='cpu')
    model = TransformerModel.build_model(state['cfg']['model'], task)
    model.load_state_dict(state['model'], strict=True)
    del state
    for layer in model.encoder.layers:
        layer.can_use_fastpath = False
    model.eval()
    return model, vocab, sp


def generate():
    import torch
    from fairseq.data.data_utils import collate_tokens
    from fairseq.sequence_generator import SequenceGenerator

    model, vocab, sp = load_model()
    decoder = SequenceGenerator([model], vocab, beam_size=CFG['beam'])
    for split in ('dev', 'test'):
        rows = sources(split)
        records = []
        for key, src in rows:
            tokens = [vocab.index(t) for t in sp.encode(src, out_type=str)]
            records.append((key, torch.tensor(tokens + [vocab.eos()])))
        records.sort(key=lambda pair: -len(pair[1]))
        outputs = {}
        batch = CFG['batch_size']
        with torch.inference_mode():
            for i in range(0, len(rows), batch):
                ids, seq = zip(*records[i:i+batch])
                inputs = dict(src_tokens=collate_tokens(seq, vocab.pad(), left_pad=True),
                              src_lengths=torch.tensor(list(map(len, seq))))
                hyps = decoder.generate([model], {'net_input': inputs})
                for key, top in zip(ids, hyps, strict=True):
                    outputs[key] = sp.decode(vocab.string(top[0]['tokens']).split())
                print(split, len(outputs), flush=True)
        result = {key: outputs[key] for key, _ in rows}
        (WORK / f'{split}.json').write_text(json.dumps(result, ensure_ascii=False), encoding='utf8')


if __name__ == '__main__':
    generate()
