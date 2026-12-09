import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import torch

from upstream import prepare_upstream


class OfficialModelSmokeTests(unittest.TestCase):
    @unittest.skipUnless(os.getenv("TIMEXER_TEST_UPSTREAM"), "Set TIMEXER_TEST_UPSTREAM to authorized official source")
    def test_two_groups_single_target_and_calendar_path(self):
        config_path=Path(__file__).resolve().parents[1]/"config.json"
        config=json.loads(config_path.read_text(encoding="utf-8"))
        torch.set_num_threads(1)
        with tempfile.TemporaryDirectory() as temporary:
            runtime=prepare_upstream(os.environ["TIMEXER_TEST_UPSTREAM"],temporary)
            with patch.object(sys,"path",[str(runtime), *sys.path]):
                from models.TimeXer import Model

                for c, features in ((1,"S"),(5,"MS")):
                    with self.subTest(channels=c):
                        args=SimpleNamespace(**config,task_name="long_term_forecast",enc_in=c,
                                             features=features,freq="m",embed="timeF",factor=1,
                                             activation="gelu")
                        torch.manual_seed(2021)
                        model=Model(args).eval()
                        x=torch.randn(2,12,c)
                        marks=torch.linspace(-0.5,0.5,12).reshape(1,12,1).repeat(2,1,1)
                        with torch.inference_mode():
                            y=model(x,marks,None,None)
                            y_without_marks=model(x,torch.zeros_like(marks),None,None)
                        self.assertEqual(tuple(y.shape),(2,1,1))
                        self.assertTrue(bool(torch.isfinite(y).all()))
                        self.assertFalse(torch.allclose(y,y_without_marks))
