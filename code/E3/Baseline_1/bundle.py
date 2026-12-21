"""Package a self-contained private Kaggle notebook. Do not embed corpus or credentials."""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
FILES = [HERE / name for name in (
    'candidates.py', 'confidence.py', 'config.json', 'context_dev.py', 'export_handoff.py', 'generate.py',
    'postedit.py', 'requirements.txt', 'research.py', 'run.py', 'stability.py',
    'test_postedit.py', 'test_research.py',
)] + [ROOT / name for name in ('code/preprocessing/dataset.py', 'code/evaluation/evaluate.py',
                                'configs/data.json')]


def packaged_source(path):
    # Apply GPU support to the bundled sources without changing the source files.
    source = path.read_text(encoding='utf8')
    replacements = {
        'generate.py': [
            ('decoder = SequenceGenerator([model], vocab, beam_size=CFG[\'beam\'])',
             'device = torch.device("cuda" if torch.cuda.is_available() else "cpu")\n'
             '    decoder = SequenceGenerator([model.to(device)], vocab, beam_size=CFG["beam"]).to(device)'),
            ('hyps = decoder.generate', 'inputs = {k: v.to(device) for k, v in inputs.items()}\n'
             '                hyps = decoder.generate'),
        ],
        'confidence.py': [
            ('from fairseq.data.data_utils import collate_tokens',
             'from fairseq.data.data_utils import collate_tokens\n'
             '    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")\n'
             '    model.to(device)'),
            ('model(tokens, lengths, previous)', 'model(tokens.to(device), lengths.to(device), previous.to(device))'),
            ('labels.unsqueeze(-1)).squeeze(-1)', 'labels.to(device).unsqueeze(-1)).squeeze(-1).cpu()'),
        ],
    }
    for old, new in replacements.get(path.name, []):
        if source.count(old) != 1:
            raise ValueError(f'Check Kaggle adapter for {path.name}')
        source = source.replace(old, new)
    if path.suffix == '.py':
        compile(source, path.name, 'exec')
    return source


def build(destination):
    cells = []

    def add(body, md=False):
        cell = dict(id=f'sn08-{len(cells):02}', cell_type='markdown' if md else 'code',
                    metadata={}, source=body.strip().splitlines(keepends=True))
        if not md:
            compile(body.strip(), cell['id'], 'exec')
            cell.update(execution_count=None, outputs=[])
        cells.append(cell)

    add("""
# SN08 · E3 Baseline_1 · Gia An
**Fairseq + Knowledge_v2** · Hán cổ → tiếng Việt

Chạy trên Kaggle ở chế độ **Private**. Bật Internet và chọn GPU T4 ×2. Gắn secret
`HF_TOKEN` có quyền đọc `SinoBridge/sn08-data`. Chọn **Save Version → Save & Run All**.
Không đặt token trong mã hoặc công khai Output. Không cần clone repo.

Notebook tạo một lần chạy độc lập. E1 sinh bản dịch, Knowledge đề xuất cách sửa,
Fairseq chấm lại ứng viên. Chọn cấu hình trên dev trước khi lấy tham chiếu test.
""", True)
    add("""
from pathlib import Path
import hashlib, json, os, shutil, subprocess, sys, tempfile

root = Path(tempfile.mkdtemp(prefix='sn08-an-', dir='/tmp'))
code = root / 'code/E3/Baseline_1'
work = root / 'artifacts/e3_an'
data = root / 'artifacts/processed/shared/v1'
corpus = root / 'corpus'
out = Path('/kaggle/working') / root.name
for folder in [code, work/'e1', data, corpus]:
    folder.mkdir(parents=True, exist_ok=True)
env = dict(os.environ, SN08_DATASET_ROOT=str(corpus), PYTHONNOUSERSITE='1')
def run(*args, **extra):
    subprocess.run(list(map(str, args)), cwd=root, env={**env, **extra}, check=True)

def digest(path):
    sha = hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda: stream.read(1048576), b''):
            sha.update(block)
    return sha.hexdigest()
""")
    add("## 1. Khôi phục mã nguồn đóng gói", True)
    sources = {p.relative_to(ROOT).as_posix(): packaged_source(p) for p in FILES}
    add('sources = ' + repr(sources) + '''
for name, body in sources.items():
    path = root / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(body, encoding='utf8')
settings = json.loads((code/'config.json').read_bytes())
print(len(sources), 'tệp mã và cấu hình')
''')
    cells[-1]['metadata']['jupyter'] = {'source_hidden': True}
    add("## 2. Tạo môi trường Python 3.10 riêng trên Kaggle và chạy kiểm thử", True)
    add("""
run(sys.executable, '-m', 'pip', 'install', '-q', 'uv', 'gdown==7.0.0', 'huggingface_hub')
run(sys.executable, '-m', 'uv', 'venv', '--seed', '--python', '3.10', root/'venv')
py = root/'venv/bin/python'
def install(*args, **extra):
    run(py, '-m', 'pip', 'install', '-q', *args, **extra)
install('pip==24.0', 'setuptools==69.5.1', 'wheel==0.43.0', 'packaging==24.0')
install('-r', code/'requirements.txt')
install('--no-deps', '--no-build-isolation', 'fairseq==0.12.2', READTHEDOCS='1')
run(py, '-m', 'unittest', 'discover', '-s', code)
device = subprocess.check_output([str(py), '-c',
    'import torch; print(torch.cuda.get_device_name(0) if torch.cuda.is_available() else "CPU")'],
    cwd=root, env=env, text=True).strip()
print(device)
""")
    add("""## 3. Tải đầu vào và kiểm tra SHA-256
Nếu Drive giới hạn tải, gắn các tệp gốc vào Kaggle Input riêng tư. Chỉ dùng tệp khớp mã kiểm tra.""", True)
    add(r"""
import gdown
from kaggle_secrets import UserSecretsClient
from huggingface_hub import snapshot_download
revision = '24cba0747463a7a47f7ce3e1a0a6314a5a8e1e8f'
def snapshot(names):
    snapshot_download('SinoBridge/sn08-data', repo_type='dataset', revision=revision,
        token=UserSecretsClient().get_secret('HF_TOKEN'), local_dir=root/'hf',
        allow_patterns=['processed/v1/'+name for name in names])
    for name in names:
        shutil.copyfile(root/'hf/processed/v1'/name, data/name)
        if name != 'manifest.json':
            expected = json.loads((data/'manifest.json').read_bytes())['files'][name]
            if digest(data/name) != expected:
                raise ValueError(name)

snapshot(['manifest.json','train.jsonl','dev.cn','dev.ids','test.cn','test.ids'])
manifest = json.loads((data/'manifest.json').read_bytes())
def restore(split):
    snapshot([split+'.vi'])
    for ext, side in [('cn','source'), ('vi','reference')]:
        spec = manifest['original_files'][split][side]
        target = corpus/split/Path(spec['name']).name
        target.parent.mkdir(parents=True, exist_ok=True)
        raw = (data/f'{split}.{ext}').read_bytes().replace(b'\r\n', b'\n')
        target.write_bytes(raw.replace(b'\n', b'\r\n'))
        if digest(target) != spec['sha256']:
            raise ValueError('Original checksum mismatch: '+target.name)

files = {'dict.shared.txt':'1nVRjSAtQ8w1ALegu_JvlBnIB2jvklzNz',
         'spm.model':'1Ub6nBbrPQH3NCCdQ_zEx7kbSfdiiHNCf',
         'checkpoint_best.pt':'1TOV7AvER9sgU6EfAJwKXazxjArFi2v30',
         'knowledge.json':'1PgfWiC2E2H8ex7n0FGZYSinqXEojX9Mw'}
for name, file_id in files.items():
    dest = (corpus if name == 'knowledge.json' else work/'e1')/name
    expected = settings['sha256'][name]
    local = next((p for p in Path('/kaggle/input').rglob(name) if p.is_file() and digest(p)==expected), None)
    if local:
        shutil.copyfile(local, dest)
    elif not dest.exists() or digest(dest) != expected:
        gdown.download(id=file_id, output=str(dest), quiet=False)
    if not dest.is_file() or digest(dest) != expected:
        raise ValueError('Kiểm tra bản gốc của '+name)
    print(name, 'OK')
""")
    add("""## 4. Dịch dev và test bằng E1 Baseline 3
Đối chiếu SHA-256 với config.json rồi lưu mã kiểm tra của bản dịch vào run.json ở bước 7.""", True)
    add("""
run(py, code/'generate.py')
generated = {s+'.json': digest(work/(s+'.json')) for s in ('dev','test')}
print('SHA-256 của bản dịch E1 khớp config.json', {k: settings['sha256'][k] == v for k,v in generated.items()})
runtime = json.loads(json.dumps(settings))
runtime['sha256'].update(generated)
(code/'config.json').write_text(json.dumps(runtime, indent=2))
""")
    add("""## 5. Chọn phương án trên dev
Thử V1, kiểm tra V2 riêng trên dev rồi so sánh V3–V6 với V1 theo SacreBLEU và chrF++.""", True)
    add("""
restore('dev')
run(py, '-c', '''
import sys
sys.path.insert(0, "code/E3/Baseline_1")
from run import create_lexicon, select, write_json, ROOT, WORK, EXPERIMENT, RUN
lex = create_lexicon()
folder = ROOT / 'metrics' / EXPERIMENT / RUN
folder.mkdir(parents=True, exist_ok=True)
write_json(folder/'selection.json', select(lex))
write_json(WORK/'lexicon.json', dict(sounds=lex[0], pairs=sorted(lex[1])))
''')
run(py, code/'context_dev.py')
run(py, code/'research.py', 'dev')
research = root/'metrics/e3_knowledge_v2/baseline_1_research'
lock = research/'dev_selection.json'
locked = digest(lock)
print('Lựa chọn trên dev', json.loads(lock.read_bytes())['chosen'])
""")
    add("## 6. Chấm test bằng cùng bộ chấm với E1 và kiểm tra độ ổn định", True)
    add("""
if digest(lock) != locked:
    raise ValueError('Dev selection changed')
restore('test')
run(py, '-c', '''
import sys, json
sys.path.insert(0, "code/E3/Baseline_1")
from run import create_lexicon, score, ROOT, EXPERIMENT, RUN
lex = create_lexicon()
policy = json.loads((ROOT/'metrics'/EXPERIMENT/RUN/'selection.json').read_bytes())['selected']
print(score('test', lex, None, 'baseline3_replay_an', True))
print(score('test', lex, policy, RUN, True))
''')
run(py, code/'research.py', 'test')
run(py, code/'stability.py')
""")
    add("## 7. So sánh kết quả và lưu Output riêng tư", True)
    add("""
import pandas as pd
records = []
for p in sorted((root/'metrics').glob('*/*/test.json')):
    metric = json.loads(p.read_bytes())
    records.append(dict(run=metric['run_id'], count=metric['sample_count'], **metric['scores']))
table = pd.DataFrame(records).set_index('run')
assert len(table)==6 and (table['count']==510).all()
table['delta_bleu'] = table.sacrebleu - table.loc['baseline3_replay_an','sacrebleu']
display(table.round(4))
table.delta_bleu.plot.barh(title='Chênh lệch SacreBLEU so với E1', figsize=(8,3))
out.mkdir(parents=True, exist_ok=True)
table.to_csv(out/'comparison.csv')
for folder in ['metrics','predictions','code','configs']:
    shutil.copytree(root/folder, out/folder, dirs_exist_ok=True, ignore=shutil.ignore_patterns('__pycache__'))
shutil.copyfile(work/'lexicon.json', out/'lexicon.json')
(out/'run.json').write_text(json.dumps(dict(revision=revision, input_hashes=settings['sha256'],
    generated=generated, dev_lock=locked, platform='Kaggle', device=device), indent=2))
print('Output riêng tư', out)
""")
    add("""## 8. Bàn giao Baseline_1 và chuẩn bị đánh giá thủ công

Xuất bản dịch V6 đã chọn trên dev theo mã `Baseline_1`. Tệp `review.csv` lấy 100 câu
test đầu tiên. Điền 1 nếu có lỗi, 0 nếu không có lỗi, để trống nếu chưa chấm.
Giữ ZIP dự đoán và CSV trong phạm vi nhóm được cấp quyền.""", True)
    add("""
run(py, code/'export_handoff.py', out, out)
print('Điểm chính', out/'metrics/e3_knowledge_v2/Baseline_1/test.json')
print('Bảng đánh giá riêng tư', out/'review.csv')
""")
    doc = dict(nbformat=4, nbformat_minor=5, cells=cells, metadata={
        'kernelspec': dict(display_name='Python 3', language='python', name='python3')})
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(json.dumps(doc, indent=1, ensure_ascii=False)+'\n', encoding='utf8')


if __name__ == '__main__':
    build(HERE / 'E3_Baseline_1.ipynb')
