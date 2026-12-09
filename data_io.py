"""Read the original US monthly counts and align covariates to forecast history."""

import csv
import hashlib
import math
from bisect import bisect_right
from datetime import date, datetime
from pathlib import Path

import numpy as np
from openpyxl import load_workbook


TARGET = "US_CRIME"
MONTH_NAMES = {
    name: number for number, name in enumerate(
        "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split(), start=1
    )
}


def month_start(value):
    if isinstance(value, datetime):
        value = value.date()
    if not isinstance(value, date):
        value = date.fromisoformat(str(value).strip())
    if value.day != 1:
        raise ValueError(f"需要月初日期，收到 {value}")
    return value


def add_months(month, count):
    year, month_index = divmod(month.year * 12 + month.month - 1 + count, 12)
    return date(year, month_index + 1, 1)


def input_directory(root):
    root = Path(root)
    if (root / "VCDB_monthly_country_event_count.csv").is_file():
        return root
    if (root / "参考文献").is_dir():
        return root / "参考文献"
    candidates = list(root.glob("数据*第一次/参考文献"))
    if len(candidates) != 1:
        raise FileNotFoundError(
            "Missing VCDB_monthly_country_event_count.csv in the configured input directory. "
            "See data/README.md or supply a directory with --source-root."
        )
    return candidates[0]


def read_us_counts(path):
    with path.open(encoding="gb18030", newline="") as stream:
        reader = csv.DictReader(stream)
        rows = [row for row in reader if row["Country"].strip() == "US"]
    if len(rows) != 1:
        raise ValueError(f"{path.name} 中应有且仅有一行 US")

    counts = {}
    for label, value in rows[0].items():
        if label in {"Country", "Total Events"}:
            continue
        month, year = label.split("-")
        year = int(year)
        date_key = date(1900 + year if year >= 70 else 2000 + year, MONTH_NAMES[month], 1)
        if date_key in counts:
            raise ValueError(f"VCDB 存在重复月份：{date_key}")
        if value is None or not value.strip():
            continue
        count = int(value)
        if count < 0:
            raise ValueError(f"VCDB 案件数为负：{date_key}")
        counts[date_key] = count
    return counts


def read_monthly_series(path, date_column, value_column):
    if path.suffix.lower() == ".csv":
        with path.open(encoding="utf-8-sig", newline="") as stream:
            reader = csv.reader(stream)
            header = next(reader)
            rows = list(reader)
    elif path.suffix.lower() == ".xlsx":
        book = load_workbook(path, read_only=True, data_only=True)
        try:
            reader = iter(book.active.values)
            header = next(reader)
            rows = list(reader)
        finally:
            book.close()
    else:
        raise ValueError(f"外生变量支持 .csv 和 .xlsx：{path}")

    date_index, value_index = header.index(date_column), header.index(value_column)
    observations = {}
    for row in rows:
        if not row or row[date_index] in (None, ""):
            continue
        month = month_start(row[date_index])
        value = float(row[value_index])
        if month in observations or not math.isfinite(value):
            raise ValueError(f"{path.name} 的记录重复或无效：{month}")
        observations[month] = value
    return observations


def aligned_series(observations, months, spec, mode):
    if mode == "monthly_tables":
        missing = [month for month in months if month not in observations]
        if missing:
            raise ValueError(f"{spec['name']} 缺少 {len(missing)} 个月，首个为 {missing[0]}")
        return [observations[month] for month in months]

    interval = spec.get("anchor_every_months", 1)
    lag = spec.get("lag_months", 0)
    if interval not in (1, 3, 12) or not isinstance(lag, int) or lag < 0:
        raise ValueError(f"{spec['name']} 的频率或滞后期配置有误")
    # Select the source observation months, then carry each value forward after its lag.
    releases = sorted(
        (add_months(month, lag), value)
        for month, value in observations.items()
        if (month.month - 1) % interval == 0
    )
    release_dates = [month for month, _ in releases]
    if not release_dates or months[0] < release_dates[0]:
        raise ValueError(f"{spec['name']} 无法覆盖 {months[0]}，请核对起始月和滞后期")
    if add_months(release_dates[-1], interval) <= months[-1]:
        raise ValueError(f"{spec['name']} 的末尾缺少按频率应有的原始观测")
    for prior, current in zip(release_dates, release_dates[1:]):
        if prior < months[-1] and current > months[0] and add_months(prior, interval) != current:
            raise ValueError(f"{spec['name']} 在 {prior} 和 {current} 之间缺少原始观测")
    return [releases[bisect_right(release_dates, month) - 1][1] for month in months]


def load_data(config, project, include_exogenous):
    project = project.resolve()
    ref = input_directory(project / config["source_root"])
    source = ref / "VCDB_monthly_country_event_count.csv"
    if not source.is_file():
        raise FileNotFoundError(f"Missing {source.name}. See data/README.md.")
    counts = read_us_counts(source)
    start, end = (month_start(config[key]) for key in ("study_start", "test_end"))
    length = (end.year - start.year) * 12 + end.month - start.month + 1
    if length <= 0:
        raise ValueError("study_start 需要早于 test_end")
    months = [add_months(start, i) for i in range(length)]
    missing = [month for month in months if month not in counts]
    if missing:
        raise ValueError(f"VCDB 缺少 {len(missing)} 个月的美国案件数，首个为 {missing[0]}")

    covariates = {}
    sources = {TARGET: source}
    mode = config["exogenous_mode"]
    if mode not in {"lagged_anchors", "monthly_tables"}:
        raise ValueError(f"未知外生变量模式：{mode}")
    if include_exogenous:
        for spec in config["exogenous"]:
            name = spec["name"]
            if name in sources or name in {"date", "split"}:
                raise ValueError(f"外生变量名称重复或保留：{name}")
            folder = project if spec.get("relative_to") == "project" else ref
            file = (folder / spec["file"]).resolve()
            if not file.is_file():
                raise FileNotFoundError(f"Missing input {file.name} for {name}. See data/README.md.")
            observations = read_monthly_series(file, spec["date_column"], spec["value_column"])
            covariates[name] = aligned_series(observations, months, spec, mode)
            sources[name] = file
        if not covariates:
            raise ValueError("添加组至少需要一列外生变量")

    target = [counts[month] for month in months]
    # The official MS path interprets the last input column as the forecast target.
    names = [*covariates, TARGET]
    data = np.column_stack([*covariates.values(), target]).astype(np.float64)
    provenance = {}
    for name, file in sources.items():
        file = file.resolve()
        path_label = file.relative_to(project).as_posix() if file.is_relative_to(project) else file.name
        provenance[name] = {"file": path_label, "sha256": hashlib.sha256(file.read_bytes()).hexdigest()}
    return months, names, data, provenance
