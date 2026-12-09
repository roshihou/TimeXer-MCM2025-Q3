import tempfile
import unittest
from pathlib import Path

import numpy as np

from data_io import load_data
from run import public_config, standardize_from_training


class PreprocessingTests(unittest.TestCase):
    def test_standardization_does_not_fit_future_values(self):
        values = np.array([[1.,4.],[3.,4.],[1000.,7.]])
        scaled, mean, std = standardize_from_training(values,2)
        np.testing.assert_array_equal(mean,[2.,4.])
        np.testing.assert_array_equal(std,[1.,1.])
        np.testing.assert_array_equal(scaled,[[-1.,0.],[1.,0.],[998.,3.]])

    def test_data_path_is_relative_to_project_and_target_is_last(self):
        with tempfile.TemporaryDirectory() as temporary:
            project=Path(temporary)
            data=project/"relative"
            data.mkdir()
            (data/"VCDB_monthly_country_event_count.csv").write_text(
                "Country,Total Events,Jan-21,Feb-21\nUS,10,3,7\n",encoding="ascii")
            (data/"cov.csv").write_text("date,value\n2021-01-01,10\n2021-02-01,11\n",encoding="ascii")
            config={"source_root":"relative", "study_start":"2021-01-01", "test_end":"2021-02-01",
                    "exogenous_mode":"monthly_tables", "exogenous":[
                        {"name":"z", "file":"cov.csv", "date_column":"date", "value_column":"value"}]}
            _, names, arr, sources = load_data(config, project, True)
            self.assertEqual(names,["z","US_CRIME"])
            self.assertEqual(sources["z"]["file"],"relative/cov.csv")
            np.testing.assert_array_equal(arr,[[10,3],[11,7]])

    def test_public_config_removes_absolute_paths(self):
        with tempfile.TemporaryDirectory() as temporary:
            config={"source_root":str(Path(temporary).resolve()), "exogenous":[
                {"file":str((Path(temporary)/"input.csv").resolve())}]}
            result=public_config(config)
            self.assertEqual(result["source_root"],"external-input-directory")
            self.assertEqual(result["exogenous"][0]["file"],"input.csv")
            self.assertNotEqual(config["exogenous"], result["exogenous"])
