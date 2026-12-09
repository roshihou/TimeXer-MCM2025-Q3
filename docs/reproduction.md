# Installation and reproduction

## Environment and pinned source

The prior reported local environment is Windows x64, Python 3.13.12, PyTorch 2.15.0+cpu and the packages in `requirements.txt`. Set up an isolated virtual environment outside the candidate folder, activate it, and install the CPU torch wheel from the official index before installing the pinned requirements. The requirements pin the dependencies listed there. They do not lock all platform-dependent transitive packages.

Obtain authorized, exact bytes from the fixed TimeXer revision for these four paths. A checkout that has converted line endings can fail the verification. The code uses the expected SHA-256 values in `upstream.py` for each file and constructs its own empty Python package initializers in a temporary directory. [Fixed upstream tree](https://github.com/thuml/TimeXer/tree/76011909357972bd55a27adba2e1be994d81b327)

```text
models/TimeXer.py
layers/Embed.py
layers/SelfAttention_Family.py
utils/masking.py
```

In the PowerShell examples below, `$Upstream` is the directory containing those four source paths. Use a new `--output` directory for each run.

## Option A — Frozen historical reconstruction

Place all five authorized inputs according to the [input layout](../data/README.md) and compare their hashes to the [frozen manifest](data_provenance.md#frozen-input-checksums). The default config retains the archived research settings. Record any path-only overrides and keep generated row-level data outside the candidate file set.

```powershell
python run.py --upstream-dir $Upstream --ensemble-plot --output ../timexer-historical-12m
python run.py --upstream-dir $Upstream --seq-len 24 --patch-len 6 --output ../timexer-historical-24m
python diagnose.py --upstream-dir $Upstream --scenario baseline_24 macro_24 baseline_12 macro_12 --output ../timexer-diagnosis-rerun
```

`--source-root` redirects the VCDB CSV and three workbook locations. The historical FRED path is relative to the project as configured. To use a different FRED location, provide a copy of the config with an appropriate `file` path via `--config`. The diagnostics loader reads both `lagged_anchors` and `monthly_tables`, including when a subset of the case list is requested. The command writes metrics, predictions, charts and metadata for new runs. Metadata records source hashes, versions and parameters without writing absolute source paths in the ordinary input fields.

## Option B — Rebuild from retrievable series

Use the source links and units in the provenance document. Track which VCDB snapshot and incident date field are used, the country and time filters, and whether the input series are vintage-specific. If versions or series definitions differ, the resulting experiment represents a new data build. The archived benchmark remains attached to the frozen inputs.

## Option C — Fully synthetic execution

### Level 1: source-free offline data-pipeline check

After installing NumPy, PyTorch and openpyxl, run from the repository root (choose a new output directory):

```powershell
python scripts/run_offline_demo.py --output ../timexer-offline-output
```

No official source, actual observations or runtime network access is needed. The script generates deterministic toy inputs, uses the real alignment, training-only scaling and window functions, and scores a last-observation forecast. The output is marked synthetic and is not a TimeXer model result.

### Level 2: actual official TimeXer on synthetic data

```powershell
python scripts/run_demo.py --upstream-dir $Upstream --output ../timexer-demo-output
```

This runs generation, alignment, standardization, two-group training, validation, rolling prediction, evaluation and plot creation. It uses the same official model and pipeline with two seeds and a brief schedule. Synthetic outputs carry `SYNTHETIC_DEMO.txt`, `data_kind=synthetic_demo` in metadata and a banner on both figures. The source acquisition condition applies to the demo as well.

## Regression checks

```powershell
$env:TIMEXER_TEST_UPSTREAM = $Upstream
python -m unittest discover -s tests -v
```

With the variable set, the suite additionally verifies the output shape and calendar path on the actual checked official sources. Without it, the implementation-independent checks run and the official forward test is skipped. The checks do not train on the historic records.

A fresh environment was created without inherited packages, but installation of the pinned torch version from the accessible CPU index failed. The fully pinned installation remains unverified. The Linux compatibility check used preinstalled packages (versions differ from the archived Windows environment).
