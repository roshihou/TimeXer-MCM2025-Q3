"""Train the official TimeXer on the 2025 ICM Problem F monthly US series."""

import argparse
import copy
import csv
import json
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import torch
from torch import nn
from torch.utils.data import DataLoader, TensorDataset

from data_io import load_data, month_start
from upstream import COMMIT, prepare_upstream


PROJECT = Path(__file__).resolve().parent
GROUPS = ("baseline", "add")


def validate_config(config):
    positive = ("seq_len", "patch_len", "pred_len", "d_model", "d_ff", "n_heads",
                "e_layers", "batch_size", "max_epochs", "patience")
    for name in positive:
        if not isinstance(config[name], int) or config[name] < 1:
            raise ValueError(f"{name} 需要是正整数")
    if config["seq_len"] % config["patch_len"]:
        raise ValueError("seq_len 需要能被 patch_len 整除")
    if config["d_model"] % config["n_heads"] or config["d_model"] % 2:
        raise ValueError("d_model 需要为偶数且能被 n_heads 整除")
    if not (0 <= config["dropout"] < 1 and config["learning_rate"] > 0):
        raise ValueError("dropout 或 learning_rate 超出允许范围")
    seeds = config["seeds"]
    if not seeds or len(set(seeds)) != len(seeds) or any(
        not isinstance(seed, int) or seed < 0 or seed >= 2**63 for seed in seeds
    ):
        raise ValueError("seeds 需要是互不重复的非负整数")


def make_windows(data, marks, start, stop, lookback):
    inputs = np.stack([data[i - lookback:i] for i in range(start, stop)])
    calendar = np.stack([marks[i - lookback:i] for i in range(start, stop)])
    return torch.from_numpy(inputs), torch.from_numpy(calendar)


def make_dataset(data, marks, start, end, lookback, horizon):
    stop = end - horizon + 1
    inputs, calendar = make_windows(data, marks, start, stop, lookback)
    labels = np.stack([data[i:i + horizon, -1] for i in range(start, stop)])
    return TensorDataset(inputs, calendar, torch.from_numpy(labels))


def mse_mae(prediction, actual):
    errors = np.asarray(prediction, dtype=np.float64) - actual
    return float(np.mean(errors ** 2)), float(np.mean(np.abs(errors)))


def fit(model_type, model_args, train, validation, test_inputs, seed, config):
    torch.manual_seed(seed)
    model = model_type(model_args)
    optimizer = torch.optim.Adam(model.parameters(), lr=config["learning_rate"])
    loss_function = nn.MSELoss()
    train_batches = DataLoader(
        train, batch_size=config["batch_size"], shuffle=True,
        generator=torch.Generator().manual_seed(seed),
    )
    best_loss, best_epoch, best_weights = float("inf"), 0, None
    for epoch in range(1, config["max_epochs"] + 1):
        model.train()
        for inputs, calendar, target in train_batches:
            optimizer.zero_grad(set_to_none=True)
            prediction = model(inputs, calendar, None, None).squeeze(-1)
            loss = loss_function(prediction, target)
            loss.backward()
            optimizer.step()

        model.eval()
        with torch.inference_mode():
            inputs, calendar, target = validation.tensors
            prediction = model(inputs, calendar, None, None).squeeze(-1)
            validation_loss = loss_function(prediction, target).item()
        if not np.isfinite(validation_loss):
            raise ValueError(f"验证损失不是有限数值：seed={seed}, epoch={epoch}")
        if validation_loss < best_loss:
            best_loss, best_epoch = validation_loss, epoch
            best_weights = copy.deepcopy(model.state_dict())
        if epoch - best_epoch >= config["patience"]:
            break

    model.load_state_dict(best_weights)
    # Take lead one from each rolling origin, including the last plotted month.
    with torch.inference_mode():
        test_prediction = model(*test_inputs, None, None)[:, 0, 0].numpy()
    return test_prediction.astype(np.float64), best_epoch, best_loss


def standardize_from_training(values, train_end):
    train_mean = values[:train_end].mean(axis=0)
    train_std = values[:train_end].std(axis=0)
    train_std[train_std == 0] = 1.0
    scaled = ((values - train_mean) / train_std).astype(np.float32)
    return scaled, train_mean, train_std


def run_group(model_type, group, values, months, train_end, test_start, config):
    lookback, horizon = config["seq_len"], config["pred_len"]
    if train_end < lookback + horizon or test_start - train_end < horizon:
        raise ValueError("Too few training or validation months for this lookback and horizon.")
    group_values = values[:, -1:] if group == "baseline" else values
    scaled, train_mean, train_std = standardize_from_training(group_values, train_end)
    # The same MonthOfYear feature used by the official monthly timeF encoding.
    calendar = np.array(
        [[(day.month - 1) / 11.0 - 0.5] for day in months], dtype=np.float32
    )
    train = make_dataset(scaled, calendar, lookback, train_end, lookback, horizon)
    validation = make_dataset(scaled, calendar, train_end, test_start, lookback, horizon)
    test_inputs = make_windows(scaled, calendar, test_start, len(months), lookback)
    model_args = SimpleNamespace(
        **config, task_name="long_term_forecast", enc_in=group_values.shape[1],
        features="S" if group == "baseline" else "MS", freq="m", embed="timeF",
        factor=1, activation="gelu",
    )
    actual = group_values[test_start:, -1]
    metrics, predictions = [], {}
    for seed in config["seeds"]:
        estimate, best_epoch, val_loss = fit(
            model_type, model_args, train, validation, test_inputs, seed, config
        )
        prediction = estimate * train_std[-1] + train_mean[-1]
        if not np.isfinite(prediction).all():
            raise ValueError(f"{group} 的预测出现非有限数值：seed={seed}")
        test_mse, test_mae = mse_mae(prediction, actual)
        metrics.append({
            "group": group, "seed": seed, "best_epoch": best_epoch,
            "validation_mse_scaled": val_loss,
            "test_mse": test_mse, "test_mae": test_mae,
        })
        predictions[seed] = prediction
        print(f"{group} seed={seed}: epoch={best_epoch}, MSE={test_mse:.4f}, "
              f"MAE={test_mae:.4f}", flush=True)
    return metrics, predictions


def write_csv(path, header, rows):
    with path.open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(header)
        writer.writerows(rows)


def plot_forecasts(path, months, actual, groups, metrics, forecasts, ensemble=False, synthetic=False):
    from matplotlib.backends.backend_agg import FigureCanvasAgg
    from matplotlib.dates import DateFormatter, MonthLocator
    from matplotlib.figure import Figure

    figure = Figure(figsize=(11, 3.1 * len(groups) + 0.5), layout="constrained")
    FigureCanvasAgg(figure)
    if synthetic:
        figure.suptitle("SYNTHETIC DEMO | Illustrative data")
    axes = figure.subplots(len(groups), 1, sharex=True, sharey=True, squeeze=False)[:, 0]
    for axis, group in zip(axes, groups):
        if ensemble:
            prediction = np.mean(list(forecasts[group].values()), axis=0)
            mse, _ = mse_mae(prediction, actual)
            selection = f"mean forecast of {len(forecasts[group])} seeds"
        else:
            runs = [row for row in metrics if row["group"] == group]
            best = min(runs, key=lambda row: row["validation_mse_scaled"])
            seed, mse = best["seed"], best["test_mse"]
            prediction = forecasts[group][seed]
            selection = f"seed {seed}"
        title = "Add — with covariates" if group == "add" else "Baseline — no demographic covariates"
        axis.set_title(f"{title}  |  {selection}  |  MSE {mse:.2f}", loc="left")
        axis.plot(months, actual, label="Actual", color="#234e70", linewidth=1.9)
        axis.plot(months, prediction, label="Forecast", color="#bb4d30", linewidth=1.8)
        axis.set_ylabel("US monthly incidents")
        axis.grid(axis="y", color="#dce3e8", linewidth=0.8)
        axis.legend(loc="upper right", frameon=False, ncols=2)
    axes[-1].xaxis.set_major_locator(MonthLocator(bymonth=(2, 5, 8, 11)))
    axes[-1].xaxis.set_major_formatter(DateFormatter("%Y-%m"))
    figure.savefig(path, dpi=145, facecolor="white")


def public_config(config):
    cleaned = dict(config)
    source = Path(config["source_root"])
    if source.is_absolute() or ".." in source.parts:
        cleaned["source_root"] = "external-input-directory"
    cleaned["exogenous"] = []
    for values in config["exogenous"]:
        spec = dict(values)
        file = Path(spec["file"])
        if file.is_absolute() or ".." in file.parts:
            spec["file"] = file.name
        cleaned["exogenous"].append(spec)
    return cleaned


def save_results(output, config, groups, dates, names, data, provenance,
                 train_end, test_start, metrics, forecasts, ensemble_plot):
    test_dates, actual = dates[test_start:], data[test_start:, -1]
    splits = ["train"] * train_end + ["validation"] * (test_start - train_end)
    splits += ["test"] * len(test_dates)
    summaries = []
    for group in groups:
        scores = [row for row in metrics if row["group"] == group]
        curve_seed = min(scores, key=lambda row: row["validation_mse_scaled"])["seed"]
        mses = [row["test_mse"] for row in scores]
        maes = [row["test_mae"] for row in scores]
        summaries.append((group, len(scores), min(mses), np.mean(mses), np.mean(maes), curve_seed))

    synthetic = config.get("data_kind") == "synthetic_demo"
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output.parent, prefix=".timexer-") as temporary:
        directory = Path(temporary)
        write_csv(directory / "prepared_monthly.csv", ["date", *names, "split"], (
            (month, *row[:-1], int(row[-1]), split) for month, row, split in zip(dates, data, splits)
        ))
        write_csv(directory / "metrics.csv", list(metrics[0]), (row.values() for row in metrics))
        write_csv(directory / "summary.csv",
                  ("group", "runs", "mse_min", "mse_mean", "mae_mean", "curve_seed"), summaries)
        write_csv(directory / "predictions.csv", ("date", "group", "seed", "actual", "prediction"), (
            (month, group, seed, int(observed), predicted)
            for group in groups for seed, estimate in forecasts[group].items()
            for month, observed, predicted in zip(test_dates, actual, estimate)
        ))
        metadata = {
            "upstream_commit": COMMIT, "python_version": sys.version.split()[0],
            "torch_version": str(torch.__version__), "numpy_version": np.__version__,
            "device": "cpu", "groups": groups, "input_columns": names, "sources": provenance,
            "counts": {"train": train_end, "validation": test_start - train_end, "test": len(test_dates)},
            "evaluation": "rolling lead-one forecasts using observed history before each target month",
            "data_kind": "synthetic_demo" if synthetic else "historical",
            "config": public_config(config),
        }
        (directory / "run_metadata.json").write_text(
            json.dumps(metadata, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
        plot_forecasts(directory / "forecast.png", test_dates, actual, groups, metrics, forecasts,
                       synthetic=synthetic)
        if ensemble_plot:
            plot_forecasts(directory / "forecast_ensemble.png", test_dates, actual, groups,
                           metrics, forecasts, ensemble=True, synthetic=synthetic)
        if synthetic:
            (directory / "SYNTHETIC_DEMO.txt").write_text(
                "Generated toy data. These metrics are not historical evidence.\n", encoding="utf-8"
            )
        directory.rename(output)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=PROJECT / "config.json")
    parser.add_argument("--upstream-dir", type=Path, required=True,
                        help="Directory containing the four authorized, exact TimeXer files.")
    parser.add_argument("--source-root", type=Path, help="Override the original source directory.")
    parser.add_argument("--groups", choices=GROUPS, nargs="+", default=GROUPS)
    parser.add_argument("--seeds", type=int, nargs="+", help="Override the random seeds in config.json.")
    parser.add_argument("--seq-len", type=int, help="Override the number of historical months.")
    parser.add_argument("--patch-len", type=int, help="Override the number of months per patch.")
    parser.add_argument("--ensemble-plot", action="store_true", help="Also plot forecasts averaged over seeds.")
    parser.add_argument("--output", type=Path, help="New directory for the CSVs and plot.")
    args = parser.parse_args()
    config = json.loads(args.config.read_text(encoding="utf-8-sig"))
    if args.source_root:
        config["source_root"] = str(args.source_root.resolve())
    if args.seeds:
        config["seeds"] = args.seeds
    if args.seq_len is not None:
        config["seq_len"] = args.seq_len
    if args.patch_len is not None:
        config["patch_len"] = args.patch_len
    validate_config(config)
    groups = tuple(dict.fromkeys(args.groups))
    run_name = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    output = (args.output or PROJECT / "runs" / run_name).resolve()
    if output.exists():
        raise ValueError(f"结果目录已经存在，请使用一个新的路径：{output}")

    dates, names, values, provenance = load_data(config, PROJECT, "add" in groups)
    train_end, test_start = (dates.index(month_start(config[key]))
                             for key in ("validation_start", "test_start"))
    print(f"Test: {dates[test_start]} to {dates[-1]} ({len(dates) - test_start} months)", flush=True)
    torch.set_num_threads(1)
    torch.use_deterministic_algorithms(True)
    with tempfile.TemporaryDirectory(prefix="timexer-upstream-") as temporary:
        runtime = prepare_upstream(args.upstream_dir, temporary)
        sys.path.insert(0, str(runtime))
        try:
            from models.TimeXer import Model

            metrics, forecasts = [], {}
            for group in groups:
                scores, forecasts[group] = run_group(Model, group, values, dates, train_end, test_start, config)
                metrics.extend(scores)
        finally:
            sys.path.pop(0)
    save_results(output, config, groups, dates, names, values, provenance,
                 train_end, test_start, metrics, forecasts, args.ensemble_plot)
    print(f"Results: {output}", flush=True)


if __name__ == "__main__":
    try:
        main()
    except (OSError, KeyError, ValueError) as error:
        raise SystemExit(f"TimeXer: {error}") from error
