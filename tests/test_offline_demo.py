import csv
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import numpy as np
from openpyxl import Workbook
from data_io import read_monthly_series, read_us_counts
from run import make_windows, standardize_from_training
from scripts.run_offline_demo import evaluate
from scripts.generate_demo_data import generate


class OfflineChecks(unittest.TestCase):
    def test_demo_has_expected_windows_and_previous_value_benchmark(self):
        with tempfile.TemporaryDirectory() as temp:
            source=Path(temp)/'input'; generate(source)
            with patch('socket.socket.connect', side_effect=AssertionError('network not allowed')):
                meta, rows=evaluate(source)
            self.assertEqual((meta['train_windows'], meta['validation_windows'],meta['test_windows']),(24,12,12))
            self.assertFalse(meta['official_model_executed'])
            self.assertEqual(len(rows),12)
            self.assertTrue(all(r[3]=='synthetic_demo' for r in rows))
            for left,right in zip(rows,rows[1:]):
                self.assertEqual(left[1],right[2])
            err=np.array([r[1]-r[2] for r in rows])
            self.assertAlmostEqual(meta['mse'],float(np.mean(err**2)))
            self.assertAlmostEqual(meta['mae'],float(np.mean(abs(err))))

    def test_future_target_does_not_change_current_window_or_scaler(self):
        values=np.arange(30,dtype=float).reshape(15,2)
        changed=values.copy(); changed[10:]+=10000
        a,ma,sa=standardize_from_training(values,8)
        b,mb,sb=standardize_from_training(changed,8)
        np.testing.assert_array_equal(ma,mb); np.testing.assert_array_equal(sa,sb)
        marks=np.zeros((15,1),dtype=np.float32)
        np.testing.assert_array_equal(make_windows(a,marks,10,11,4)[0].numpy(),make_windows(b,marks,10,11,4)[0].numpy())

    def test_excel_reader_and_negative_target(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp); wb=Workbook(); ws=wb.active
            ws.append(['Date','Linear Interpolation']); ws.append(['2020-01-01',12.5]); path=root/'toy.xlsx'; wb.save(path); wb.close()
            self.assertEqual(list(read_monthly_series(path,'Date','Linear Interpolation').values()),[12.5])
            p=root/'counts.csv'; p.write_text('Country,Total Events,Jan-20\nUS,-1,-1\n')
            with self.assertRaises(ValueError): read_us_counts(p)
