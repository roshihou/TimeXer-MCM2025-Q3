import unittest

import numpy as np

from run import make_dataset, make_windows


class WindowTests(unittest.TestCase):
    def setUp(self):
        dates = np.arange(152, dtype=np.float32)
        self.data = np.column_stack((1000 + dates, dates))
        self.marks = dates[:, None]

    def test_train_and_validation_labels_remain_inside_split(self):
        train = make_dataset(self.data,self.marks,12,96,12,1).tensors
        validation = make_dataset(self.data,self.marks,96,121,12,1).tensors
        self.assertEqual(tuple(train[0].shape), (84,12,2))
        self.assertEqual(tuple(validation[0].shape), (25,12,2))
        self.assertEqual(train[2][:,[0]][[0,-1]].flatten().tolist(), [12,95])
        self.assertEqual(validation[2][:,[0]][[0,-1]].flatten().tolist(), [96,120])
        self.assertEqual(validation[0][0,-1,-1].item(), 95)

    def test_rolling_history_contains_an_earlier_test_observation(self):
        x, marks = make_windows(self.data,self.marks,121,152,12)
        self.assertEqual(tuple(x.shape), (31,12,2))
        self.assertEqual(tuple(marks.shape), (31,12,1))
        for row in range(31):
            self.assertEqual(x[row,-1,-1].item(),120 + row)
            self.assertEqual(marks[row,-1,0].item(),120 + row)
