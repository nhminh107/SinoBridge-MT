"""Export the dev-selected Kaggle translations and a private annotation sheet."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

EXPERIMENT = 'e3_knowledge_v2'
RUN = 'Baseline_1'
PREDICTIONS = Path('predictions') / EXPERIMENT / RUN / 'test.jsonl'
METRICS = Path('metrics') / EXPERIMENT / RUN / 'test.json'
LABELS = ['ENTITY_ERROR', 'NUMBER_OR_TIME_ERROR']
FIELDS = ['sample_id', 'experiment_id', 'run_id', 'source', 'reference', 'prediction']


def digest(data):
    return hashlib.sha256(data).hexdigest()


def review_sheet(path, rows):
    expected = [{key: row[key] for key in FIELDS} for row in rows[:100]]
    if not path.exists():
        with path.open('x', encoding='utf-8', newline='') as stream:
            writer = csv.DictWriter(stream, fieldnames=FIELDS + LABELS)
            writer.writeheader()
            writer.writerows(expected)
    with path.open(encoding='utf-8-sig', newline='') as stream:
        reader = csv.DictReader(stream)
        if reader.fieldnames != FIELDS + LABELS:
            raise ValueError('Unexpected review columns')
        saved = list(reader)
    if [{key: row[key] for key in FIELDS} for row in saved] != expected:
        raise ValueError('Existing review belongs to different predictions or order')
    for label in LABELS:
        values = [row[label] for row in saved]
        if any(value not in ('', '0', '1') for value in values):
            raise ValueError(f'Invalid {label} annotation')
        print(label, values.count('1'), 'lỗi trên', len(values) - values.count(''), 'câu đã chấm')


def export(source, destination):
    metrics = source / 'metrics' / EXPERIMENT
    research = metrics / 'baseline_1_research'
    lock = (research / 'dev_selection.json').read_bytes()
    report = json.loads((research / 'test_comparison.json').read_bytes())
    run = json.loads((source / 'run.json').read_bytes())
    chosen = json.loads(lock)['chosen']
    if (chosen != 'v6' or report['locked_choice'] != chosen or
            digest(lock) != report['lock_sha256'] or digest(lock) != run['dev_lock']):
        raise ValueError('Expected the locked V6 selection for Baseline_1')
    original = 'baseline_1_' + chosen
    result = json.loads((metrics / original / 'test.json').read_bytes())
    payload = (source / 'predictions' / EXPERIMENT / original / 'test.jsonl').read_bytes()
    if (result['predictions']['sha256'] != digest(payload) or result['run_id'] != original
            or result['split'] != 'test' or result['experiment_id'] != EXPERIMENT
            or result['sample_count'] != 510 or result['blank_predictions'] != 0):
        raise ValueError('Invalid test metrics or predictions')
    rows = list(map(json.loads, payload.splitlines()))
    if len(rows) != 510:
        raise ValueError('Expected 510 test records')
    for i, row in enumerate(rows, 1):
        if (row['sample_id'] != f'test_{i:06d}' or not row['prediction'].strip()
                or row['experiment_id'] != EXPERIMENT or row['run_id'] != original):
            raise ValueError(f'Unexpected test record {i}')
        row['run_id'] = RUN

    # Only the run identifier changes. The UTF-8 JSONL therefore needs a new hash.
    encoded = ''.join(json.dumps(row, ensure_ascii=False) + '\n' for row in rows).encode()
    result['run_id'] = RUN
    result['predictions'] = dict(path=PREDICTIONS.as_posix(), sha256=digest(encoded))
    predictions, metric = destination / PREDICTIONS, destination / METRICS
    review = destination / 'review.csv'
    predictions.parent.mkdir(parents=True, exist_ok=True)
    metric.parent.mkdir(parents=True, exist_ok=True)
    review_sheet(review, rows)
    predictions.write_bytes(encoded)
    metric.write_text(json.dumps(result, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
    archive = destination / 'Baseline_1_review_private.zip'
    with ZipFile(archive, 'w', compression=ZIP_DEFLATED) as bundle:
        bundle.write(predictions, PREDICTIONS.as_posix())
        bundle.write(review, review.name)
    print(archive, digest(archive.read_bytes()))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path, help='Kaggle output directory containing run.json')
    parser.add_argument('destination', type=Path, help='Private handoff directory')
    args = parser.parse_args()
    export(args.source, args.destination)
