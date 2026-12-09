"""Compare covariates, policy timing, and lookbacks on common forecast dates."""

import argparse
import json
import sys
import tempfile
from concurrent.futures import ProcessPoolExecutor
from datetime import date
from pathlib import Path
from statistics import mean

import numpy as np
import torch
from torch import nn

from data_io import load_data, month_start
from run import PROJECT, mse_mae, public_config, run_group, validate_config, write_csv
from upstream import COMMIT, prepare_upstream


class LastValueTimeXer(nn.Module):
    """Learn a correction to the latest observed target in standardized units."""

    def __init__(self, settings):
        super().__init__()
        from models.TimeXer import Model

        self.correction = Model(settings)

    def forward(self, inputs, calendar, decoder, decoder_calendar):
        adjustment = self.correction(inputs, calendar, decoder, decoder_calendar)
        return inputs[:, -1:, -1:] + adjustment


def run_case(name, values, months, train_end, test_start, config, residual, runtime):
    torch.set_num_threads(1)
    torch.use_deterministic_algorithms(True)
    if str(runtime) not in sys.path:
        sys.path.insert(0, str(runtime))
    from models.TimeXer import Model

    print(f"Scenario: {name}", flush=True)
    group = "baseline" if values.shape[1] == 1 else "add"
    scores, estimates = run_group(
        LastValueTimeXer if residual else Model, group, values,
        months, train_end, test_start, config,
    )
    for row in scores:
        row["group"] = name
    return name, scores, estimates


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workers", type=int, default=3)
    parser.add_argument("--scenario", nargs="+", help="Run only the listed scenario names.")
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--config", type=Path, default=PROJECT / "config.json")
    parser.add_argument("--source-root", type=Path, help="Override the input directory.")
    parser.add_argument("--upstream-dir", type=Path, required=True,
                        help="Directory containing the four authorized, exact TimeXer files.")
    args = parser.parse_args()
    config = json.loads(args.config.read_text(encoding="utf-8-sig"))
    if args.source_root:
        config["source_root"] = str(args.source_root.resolve())
    validate_config(config)
    months, headers, normal, provenance = load_data(config, PROJECT, include_exogenous=True)
    monthly_config = dict(config, exogenous_mode="monthly_tables")
    monthly, other_headers, interpolated, _ = load_data(monthly_config, PROJECT, include_exogenous=True)
    if months != monthly or headers != other_headers:
        raise ValueError("The two covariate treatments must use identical data columns and dates.")

    start, test = [months.index(month_start(config[key])) for key in ("validation_start", "test_start")]
    target = normal[:, -1:]
    labor = normal[:, [headers.index("unemployment_rate_fred")]]
    slow_columns = [headers.index(name) for name in ("gdp_current", "internet_users", "education_expense")]
    slow = normal[:, slow_columns]
    # The law was enacted in December 2015. January 2016 is its first full month.
    policy = np.array([month >= date(2016, 1, 1) for month in months], dtype=float)[:, None]
    policy_only = np.column_stack([policy, target])
    labor_only = np.column_stack([labor, target])
    macro_policy = np.column_stack([normal[:, :-1], policy, target])
    # Swap the three lower-frequency features only, holding monthly unemployment fixed.
    monthly_macro = np.column_stack([interpolated[:, slow_columns], labor, target])

    long_window = dict(config, seq_len=24, patch_len=6)
    no_instance_norm = dict(long_window, use_norm=False)
    shorter = dict(config, seq_len=12, patch_len=3)
    shortest = dict(config, seq_len=6, patch_len=3)
    correction = dict(no_instance_norm, seq_len=12, patch_len=3)
    cases = [
        ("baseline_24", target, long_window, False),
        ("macro_24", normal, long_window, False),
        ("policy_24", policy_only, long_window, False),
        ("macro_policy_24", macro_policy, long_window, False),
        ("unemployment_24", labor_only, long_window, False),
        ("slow_macro_24", np.column_stack([slow, target]), long_window, False),
        ("interpolated_macro_24", monthly_macro, long_window, False),
        ("baseline_no_window_norm_24", target, no_instance_norm, False),
        ("macro_no_window_norm_24", normal, no_instance_norm, False),
        ("policy_no_window_norm_24", policy_only, no_instance_norm, False),
        ("macro_policy_no_window_norm_24", macro_policy, no_instance_norm, False),
        ("baseline_12", target, shorter, False),
        ("macro_12", normal, shorter, False),
        ("unemployment_12", labor_only, shorter, False),
        ("baseline_6", target, shortest, False),
        ("macro_6", normal, shortest, False),
        ("correction_baseline_12", target, correction, True),
        ("correction_macro_12", normal, correction, True),
        ("correction_unemployment_12", labor_only, correction, True),
    ]
    if args.scenario:
        by_name = {case[0]: case for case in cases}
        unknown = set(args.scenario) - by_name.keys()
        if unknown:
            parser.error(f"unknown scenarios: {', '.join(sorted(unknown))}")
        cases = [by_name[name] for name in dict.fromkeys(args.scenario)]

    output = args.output.resolve()
    if output.exists():
        parser.error("The output directory already exists. Choose a new path.")
    scores, summaries, predictions = [], [], []
    actual = target[test:, 0]
    last = target[test - 1:-1, 0]
    last_mse, last_mae = mse_mae(last, actual)
    last_val_mse, _ = mse_mae(target[start - 1:test - 1, 0], target[start:test, 0])
    summaries.append(("last_observation", 1, last_val_mse, last_mse, last_mse, last_mae))
    target_variance = float(target[:start].var())

    with tempfile.TemporaryDirectory(prefix="timexer-upstream-") as temporary, \
            ProcessPoolExecutor(max_workers=args.workers) as executor:
        runtime = prepare_upstream(args.upstream_dir, temporary)
        tasks = [executor.submit(run_case, name, values, months, start, test, settings, residual, runtime)
                 for name, values, settings, residual in cases]
        for task in tasks:
            name, rows, estimates = task.result()
            scores.extend(rows)
            summaries.append((
                name, len(rows), mean(row["validation_mse_scaled"] for row in rows) * target_variance,
                min(row["test_mse"] for row in rows), mean(row["test_mse"] for row in rows),
                mean(row["test_mae"] for row in rows),
            ))
            predictions.extend(
                (month, name, seed, int(observed), forecast)
                for seed, estimate in estimates.items()
                for month, observed, forecast in zip(months[test:], actual, estimate)
            )

    output.mkdir(parents=True, exist_ok=False)
    write_csv(output / "summary.csv", ("scenario", "seeds", "validation_mse_mean", "test_mse_min",
                                       "test_mse_mean", "test_mae_mean"), summaries)
    write_csv(output / "metrics.csv", list(scores[0]), (row.values() for row in scores))
    write_csv(output / "predictions.csv", ("date", "scenario", "seed", "actual", "prediction"), predictions)
    record = {
        "upstream_commit": COMMIT, "torch_version": str(torch.__version__),
        "python_version": sys.version.split()[0], "numpy_version": np.__version__,
        "sources": provenance, "config": public_config(config),
        "scenarios": {name: {"seq_len": settings["seq_len"], "patch_len": settings["patch_len"],
                             "use_norm": settings["use_norm"], "last_value_correction": residual}
                      for name, _, settings, residual in cases},
    }
    (output / "run_metadata.json").write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")
    if config.get("data_kind") == "synthetic_demo":
        (output / "SYNTHETIC_DEMO.txt").write_text(
            "Generated toy data. These metrics are not historical evidence.\n", encoding="utf-8"
        )
    print(f"Results: {output}", flush=True)


if __name__ == "__main__":
    main()
