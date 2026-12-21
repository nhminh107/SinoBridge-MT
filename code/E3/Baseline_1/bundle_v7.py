"""Build a private V7 notebook independently of the V6 delivery."""
from pathlib import Path
import json
from tempfile import TemporaryDirectory
from bundle import HERE, ROOT, FILES, build, packaged_source


def generate_beams():
    source = packaged_source(HERE / 'generate.py')
    replacements = [
        ('batch = CFG[\'batch_size\']', 'batch = 16'),
        ('        outputs = {}', '        outputs, beams = {}, {}'),
        ("                    outputs[key] = sp.decode(vocab.string(top[0]['tokens']).split())",
         """                    beams[key] = [dict(text=sp.decode(vocab.string(h['tokens'].cpu()).split()),
                                       score=float(h['score'])) for h in top]
                    outputs[key] = beams[key][0]['text']"""),
        ('        result = {key: outputs[key] for key, _ in rows}', """        result = {key: outputs[key] for key, _ in rows}
        (WORK / 'beams').mkdir(exist_ok=True)
        records = [dict(sample_id=k, source=s, hypotheses=beams[k]) for k, s in rows]
        (WORK / 'beams' / f'{split}.json').write_text(json.dumps(records, ensure_ascii=False), encoding='utf8')"""),
    ]
    for old, new in replacements:
        if source.count(old) != 1:
            raise ValueError('Unexpected generation source')
        source = source.replace(old, new)
    compile(source, 'generate.py', 'exec')
    return source


def build_v7(destination):
    with TemporaryDirectory() as tmp:
        path = Path(tmp) / 'base.ipynb'
        build(path)
        doc = json.loads(path.read_bytes())
    cells = doc['cells'][:16]

    def replace(index, old, new):
        cell = cells[index]
        text = ''.join(cell['source'])
        if text.count(old) != 1:
            raise ValueError(f'Unexpected cell {index}')
        cell['source'] = text.replace(old, new).splitlines(keepends=True)

    replace(0, 'Baseline_1 · Gia An', 'Baseline_1 · V7 · Gia An')
    replace(0, 'E1 sinh bản dịch, Knowledge đề xuất cách sửa,',
            'E1 sinh 5 bản dịch. V7 kết hợp độ đồng thuận, độ phủ từ vựng và gợi ý Knowledge.')
    replace(0, 'Fairseq chấm lại ứng viên.', 'Fairseq chấm từng gợi ý trên bản dịch đứng đầu.')
    extra = [HERE / name for name in ('consensus.py', 'experiment_v7.py', 'validate_v7.py', 'test_consensus.py')]
    sources = {p.relative_to(ROOT).as_posix(): packaged_source(p) for p in FILES + extra}
    sources['code/E3/Baseline_1/generate.py'] = generate_beams()
    old = ''.join(cells[3]['source']).splitlines()[0]
    replace(3, old, 'sources = ' + repr(sources))
    replace(8, 'bằng E1 Baseline 3', 'bằng E1 Baseline 3, giữ 5 ứng viên mỗi câu (batch 16)')
    replace(10, 'V3–V6 với V1', 'V3–V6 với V1, sau đó chọn cấu hình V7')
    replace(11, "print('Lựa chọn trên dev', json.loads(lock.read_bytes())['chosen'])", """
run(py, code/'experiment_v7.py', 'dev')
v7dir = research.parent / 'baseline_1_v7'
v7lock = digest(v7dir/'dev_selection.json')
print('V7 dev', json.loads((v7dir/'dev_selection.json').read_bytes())['chosen'])
""")
    replace(13, 'if digest(lock) != locked:', "if digest(lock) != locked or digest(v7dir/'dev_selection.json') != v7lock:")
    replace(13, "run(py, code/'stability.py')", """run(py, code/'experiment_v7.py', 'test')
run(py, code/'validate_v7.py')""")
    replace(15, 'len(table)==6', 'len(table)==9')
    replace(15, "dev_lock=locked,", "dev_lock=locked, v7_dev_lock=v7lock, beam_batch_size=16,")
    replace(15, "print('Output riêng tư', out)", """for name in ['review.csv','V7_review_private.zip']:
    shutil.copyfile(work/'v7'/name, out/name)
print('V7 test', json.loads((v7dir/'test.json').read_bytes())['scores'])
print('Output riêng tư', out)""")
    for c in cells:
        if c['cell_type'] == 'code':
            compile(''.join(c['source']), c['id'], 'exec')
    doc['cells'] = cells
    destination.write_text(json.dumps(doc, ensure_ascii=False, indent=1)+'\n', encoding='utf8')


if __name__ == '__main__':
    build_v7(HERE / 'E3_Baseline_1_V7.ipynb')
