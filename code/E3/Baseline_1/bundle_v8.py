"""Generate a private standalone Kaggle notebook with both V7 and V8."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from bundle import HERE, ROOT, packaged_source
from bundle_v7 import build_v7


def build_v8(destination):
    with TemporaryDirectory() as tmp:
        path = Path(tmp)/'v7.ipynb'
        build_v7(path)
        notebook = json.loads(path.read_bytes())
    cells = notebook['cells']

    def replace(index, old, new):
        text = ''.join(cells[index]['source'])
        if text.count(old) != 1:
            raise ValueError(f'Unexpected V7 notebook cell {index}')
        cells[index]['source'] = text.replace(old, new).splitlines(keepends=True)

    def append(index, text):
        cells[index]['source'] = (''.join(cells[index]['source']).rstrip()+'\n'+text).splitlines(keepends=True)

    replace(0, '· V7 ·', '· V8 ·')
    append(0, 'V8 giữ lại một phần thay đổi của V7. Những câu còn lại dùng nguyên bản E1.')
    files = [HERE/name for name in ('experiment_v8.py', 'validate_v8.py', 'test_selective.py')]
    extra = {p.relative_to(ROOT).as_posix(): packaged_source(p) for p in files}
    loop = 'for name, body in sources.items():'
    replace(3, loop, f'sources.update({extra!r})\n{loop}')
    append(10, 'V8 ưu tiên ít câu thay đổi nhất trong các mức giới hạn đạt cả hai ngưỡng trên dev.')
    append(11, """run(py, code/'experiment_v8.py', 'dev')
v8dir = research.parent / 'baseline_1_v8'
v8lock = digest(v8dir/'dev_selection.json')
print('V8 dev', json.loads((v8dir/'dev_selection.json').read_bytes())['chosen'])""")
    replace(13, '!= v7lock:', "!= v7lock or digest(v8dir/'dev_selection.json') != v8lock:")
    append(13, """run(py, code/'experiment_v8.py', 'test')
run(py, code/'validate_v8.py')""")
    replace(15, 'len(table)==9', 'len(table)==13')
    replace(15, 'v7_dev_lock=v7lock,', 'v7_dev_lock=v7lock, v8_dev_lock=v8lock,')
    replace(15, "['review.csv','V7_review_private.zip']", "['V7_review_private.zip']")
    append(15, """for name in ['review.csv','V8_review_private.zip']:
    shutil.copyfile(work/'v8'/name, out/name)
results = json.loads((v8dir/'comparison.json').read_bytes())
display(pd.DataFrame([dict(run=k, **{f:v[f] for f in ('changed','sacrebleu','chrfpp')})
                     for k,v in {'baseline_1_v7':results['v7'], **results['results']}.items()]).round(4))""")
    for cell in cells:
        if cell['cell_type'] == 'code':
            compile(''.join(cell['source']), cell['id'], 'exec')
    destination.write_text(json.dumps(notebook, ensure_ascii=False, indent=1)+'\n', encoding='utf8')


if __name__ == '__main__':
    build_v8(HERE/'E3_Baseline_1_V8.ipynb')
