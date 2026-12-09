"""Synthetic alignment, windows and last-observation benchmark; no official model."""
import argparse
import csv
import json
import sys
import tempfile
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT))
import numpy as np
from data_io import load_data, month_start
from run import make_dataset, make_windows, mse_mae, standardize_from_training
from scripts.generate_demo_data import generate

LABEL = 'SYNTHETIC DATA — DEMONSTRATION ONLY'


def evaluate(source):
    config = json.loads((PROJECT / 'examples/config.demo.json').read_text())
    config['source_root'] = str(source.resolve())
    months, names, values, provenance = load_data(config, PROJECT, True)
    train_end, test_start = [months.index(month_start(config[k])) for k in ('validation_start', 'test_start')]
    lookback = config['seq_len']
    scaled, center, scale = standardize_from_training(values, train_end)
    marks = np.array([[(d.month-1)/11-.5] for d in months], dtype=np.float32)
    train = make_dataset(scaled, marks, lookback, train_end, lookback, 1)
    val = make_dataset(scaled, marks, train_end, test_start, lookback, 1)
    test, _ = make_windows(scaled, marks, test_start, len(months), lookback)
    actual = values[test_start:, -1]
    prediction = values[test_start-1:-1, -1]
    np.testing.assert_allclose(test[:, -1, -1].numpy()*scale[-1]+center[-1], prediction, atol=1e-5)
    mse, mae = mse_mae(prediction, actual)
    metadata = dict(data_kind='synthetic_demo', label=LABEL, model='last_observation_only',
                    official_model_executed=False, months=len(months), columns=names,
                    train_windows=len(train), validation_windows=len(val), test_windows=len(test),
                    mse=mse, mae=mae, inputs=provenance)
    rows = [(str(d), float(a), float(p), 'synthetic_demo') for d,a,p in zip(months[test_start:],actual,prediction)]
    return metadata, rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', required=True, type=Path)
    args = parser.parse_args()
    output = args.output.resolve()
    if output.exists():
        parser.error('Choose a new output directory.')
    with tempfile.TemporaryDirectory(prefix='timexer-offline-') as temp:
        source = Path(temp)/'input'
        generate(source)
        meta, rows = evaluate(source)
    output.mkdir(parents=True, exist_ok=False)
    (output/'SYNTHETIC_DEMO.txt').write_text(LABEL+'\nNo TimeXer model executed.\n', encoding='utf-8')
    (output/'metadata.json').write_text(json.dumps(meta, indent=2, ensure_ascii=False)+'\n',encoding='utf-8')
    with (output/'predictions.csv').open('w',newline='',encoding='utf-8') as stream:
        writer=csv.writer(stream); writer.writerow(['date','actual','prediction','data_kind']); writer.writerows(rows)
    print(json.dumps(meta, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
