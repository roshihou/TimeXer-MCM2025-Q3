import unittest

import numpy as np

from run import mse_mae


class MetricTests(unittest.TestCase):
    def test_mse_and_mae_match_hand_calculation(self):
        actual=np.array([2.,5.,9.])
        estimate=np.array([1.,7.,6.])
        mse,mae=mse_mae(estimate,actual)
        self.assertAlmostEqual(mse,14/3)
        self.assertAlmostEqual(mae,2)

    def test_ensemble_error_is_not_average_of_seed_errors(self):
        actual=np.array([2.,5.]); low=np.array([1.,3.]); high=np.array([3.,7.])
        self.assertEqual(mse_mae((low+high)/2,actual)[0],0)
        self.assertEqual((mse_mae(low,actual)[0]+mse_mae(high,actual)[0])/2,2.5)
