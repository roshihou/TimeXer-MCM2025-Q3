import tempfile
import unittest
from datetime import date
from pathlib import Path

from data_io import aligned_series, input_directory, read_monthly_series, read_us_counts


class DataInputTests(unittest.TestCase):
    def test_extracts_us_observations_and_distinguishes_blank_from_zero(self):
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "VCDB_monthly_country_event_count.csv"
            path.write_text("Country,Total Events,Jan-19,Feb-19,Mar-19\nUS,14,0,,14\nGB,9,3,3,3\n",
                            encoding="ascii")
            self.assertEqual(input_directory(path.parent), path.parent)
            self.assertEqual(read_us_counts(path), {date(2019, 1, 1): 0, date(2019, 3, 1): 14})

    def test_ambiguous_target_is_rejected(self):
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "counts.csv"
            path.write_text("Country,Total Events,Jan-19\nUS,1,1\nUS,2,2\n", encoding="ascii")
            with self.assertRaises(ValueError):
                read_us_counts(path)

    def test_monthly_reader_rejects_duplicate_month(self):
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "series.csv"
            path.write_text("date,value\n2021-01-01,1\n2021-01-01,2\n", encoding="ascii")
            with self.assertRaises(ValueError):
                read_monthly_series(path, "date", "value")

    def test_quarter_anchor_is_available_only_after_lag(self):
        observations = {date(2019, 10, 1): 90, date(2020, 1, 1): 100,
                        date(2020, 2, 1): 999, date(2020, 4, 1): 120}
        months = [date(2020,m,1) for m in range(2,10)]
        spec = {"name":"gdp", "anchor_every_months":3, "lag_months":4}
        self.assertEqual(aligned_series(observations, months, spec, "lagged_anchors"),
                         [90,90,90,100,100,100,120,120])

    def test_monthly_mode_uses_given_month_and_rejects_a_gap(self):
        jan, feb = date(2020,1,1), date(2020,2,1)
        spec = {"name":"observable", "anchor_every_months":12, "lag_months":12}
        self.assertEqual(aligned_series({jan:1,feb:9},[jan,feb],spec,"monthly_tables"), [1,9])
        with self.assertRaises(ValueError):
            aligned_series({jan:1},[jan,feb],spec,"monthly_tables")

    def test_lagged_mode_rejects_missing_quarter(self):
        spec = {"name":"gdp", "anchor_every_months":3, "lag_months":4}
        with self.assertRaises(ValueError):
            aligned_series({date(2020,1,1):1, date(2020,7,1):3},
                           [date(2020,5,1),date(2020,11,1)],spec,"lagged_anchors")
