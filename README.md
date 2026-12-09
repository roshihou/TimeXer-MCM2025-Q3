# TimeXer-Based Time Series Forecasting with Exogenous Covariates

*A Reconstructed Forecasting Study Inspired by the 2025 ICM Problem F*

## Project Overview

This project evaluates whether mixed-frequency covariates improve next-month forecasts of **U.S. incidents recorded by the VERIS Community Database (VCDB)**. The database covers publicly disclosed incidents. The code uses the official TimeXer Transformer and implements the data preparation, model integration, training protocol, evaluation, and diagnostics for this study. The historical results concern network incidents. Applications to macro-financial forecasting are a methodological extension that remains untested here.

## Research Highlights

- **Mixed-frequency data engineering:** align quarterly, annual and monthly inputs using explicitly assumed release lags and training-only standardization.
- **Forecasting framework:** integrate the official TimeXer model at a pinned commit; evaluate rolling one-step forecasts with five paired training seeds and 19 trained diagnostic cases.
- **Historical result:** in the 12-month configuration, adding four covariates reduced mean test MSE from **20.6374 to 19.4919 (5.55%)**. Three of five paired seeds improved. The last-observation baseline achieved a better MSE of **15.2258**.
- **Evaluation boundary:** the 12-month window was chosen using the same 31-month historical test period; this is a retrospective comparison, not an independent holdout result.
- **Reproducibility:** three verified historical aggregate tables, a source-free synthetic data-pipeline demo, and a conditional official-model demo with verified user-supplied source.

## Competition Background

Problem F of the 2025 Interdisciplinary Contest in Modeling linked national cybersecurity policy, observed incidents, and demographic characteristics. This project reconstructs the U.S. forecasting comparison from the team's third question using available, verifiable inputs. [Official problem statement](https://www.contest.comap.com/undergraduate/contests/mcm/contests/2025/problems/2025_ICM_Problem_F.pdf)

## Research Question

At a fixed set of forecast origins, does adding the recorded history of four covariates improve the accuracy of single-target TimeXer forecasts? Both groups use past incident counts and the same month-of-year encoding. The comparison estimates predictive usefulness under the observed design. Identifying effects of policy or demographics requires a separate causal design.

## TimeXer Architecture and Attribution

The project uses the authors' official model at commit `76011909357972bd55a27adba2e1be994d81b327`. The model represents the target history as non-overlapping patches and the covariate histories as variable tokens. Patch-level self-attention and variable-level cross-attention exchange information through a learned global target token. The calendar sequence is an additional variable token in both groups. [TimeXer paper](https://papers.nips.cc/paper_files/paper/2024/hash/0113ef4642264adc2e6924a3cbbdf532-Abstract-Conference.html) · [Pinned upstream](https://github.com/thuml/TimeXer/tree/76011909357972bd55a27adba2e1be994d81b327)

## Data and Exogenous Covariates

| Series | Frequency of the anchors used | Publication lag assumed |
| --- | --- | ---: |
| U.S. incident counts recorded by VCDB | Monthly target | Prior observed counts used |
| Current-dollar GDP | Quarterly | 4 months |
| Internet use indicator | Annual | 12 months |
| Education expenditure indicator | Annual | 12 months |
| FRED `UNRATE` | Monthly | 1 month |

The data guide distinguishes frozen files, identified sources, and candidate sources. [Data provenance](docs/data_provenance.md)

## Temporal Alignment and Leakage Control

`lagged_anchors` shifts the quarterly, annual, or monthly anchors by the stated lag and carries the latest available value forward. The training block alone determines the global mean and standard deviation. Release lags approximate availability. Actual release dates, vintage revisions, and VCDB reporting delays were not reconstructed. `monthly_tables` directly reads the supplied monthly columns for a retrospective diagnostic and can include interpolation based on later observations.

## Mathematical and Computational Framework

For month $t$, the inputs span months $t-12$ through $t-1$, and the supervised target is $y_t$. Training minimizes squared error on the standardized target. Predictions are mapped back to event counts for MSE and MAE. The release uses Python, PyTorch, NumPy and `openpyxl` for the historical Excel inputs. The output tables can also be analyzed with pandas. [Methodology and formulas](docs/methodology.md)

```mermaid
flowchart TD
    Counts[Monthly VCDB incident counts] --> Align[Release-lag adjustment and temporal alignment]
    Covariates[Mixed-frequency covariate histories] --> Align
    Align --> Windows[Sliding-window construction]
    Windows --> Model[Official TimeXer model]
    Model --> Fit[Training and validation]
    Fit --> Forecast[Rolling one-step-ahead forecasts]
    Forecast --> Evaluate[Multi-seed evaluation and diagnostics]
```

## Model Configuration

The historical default is a 12-month lookback, 3-month patch length and one-month horizon. Hidden size is 32, feed-forward size is 64, with four attention heads, two encoder layers and dropout of 0.1. The learning rate is 0.001, batch size is 16 and the maximum training length is 100 epochs. Early-stopping patience is 15 and within-window normalization is enabled. Seeds are `2021, 15, 42, 77, 123`. [Frozen configuration](config.json)

## Training and Validation

| Split | Inclusive months | Observation months | Lead-one windows |
| --- | --- | ---: | ---: |
| Train | 2009-01 to 2016-12 | 96 | 84 |
| Validation | 2017-01 to 2019-01 | 25 | 25 |
| Historical test | 2019-02 to 2021-08 | 31 | 31 |

Adam updates the model on shuffled training batches. Each run retains the weights of the epoch with the lowest validation MSE. Both groups use the same dates, seeds, optimizer and early-stopping settings.

## Rolling One-Step-Ahead Forecasting

Each group and seed is trained once. At each test origin, inputs include the earlier observed months, including already observed months in the test period. The test step reads only the first forecast lead. This protocol evaluates monthly updates given newly observed history.

## Historical Experimental Results

| Metric | Without covariates | With covariates |
| --- | ---: | ---: |
| Mean test MSE across five seeds | 20.6374 | 19.4919 |
| Mean test MAE across five seeds | 3.4128 | 3.3593 |
| Minimum test MSE | 18.1647 | 15.6833 |
| MSE of the equal-weight ensemble forecast | 18.9361 | 17.7964 |

The relative reduction is `(20.6374 - 19.4919) / 20.6374`, or **5.55%**. Minimum MSE uses the best test score across seeds. The ensemble averages predictions at each date before scoring. The validation-selected plot seed, 2021 in both groups, has test MSE of 18.1647 and 18.2324. [Historical results and evaluation details](docs/experiment_results.md) · [Frozen summary table](results_12m/summary.csv)

## Naive Baseline Comparison

Predicting the last observed value, $\hat y_t=y_{t-1}$, achieved **test MSE 15.2258** and **test MAE 2.8387** on the same dates. It outperformed both TimeXer groups and their ensembles under this protocol.

## Ablation and Diagnostic Experiments

| Lookback | Patch length | Without covariates MSE | With covariates MSE |
| --- | --- | ---: | ---: |
| 24 months | 6 months | 25.4579 | 26.5125 |
| 12 months | 3 months | 20.6374 | 19.4919 |
| 6 months | 3 months | 18.3083 | 18.9284 |

The above values are mean test MSE over five seeds. The 24-to-12 comparison changes both lookback and patch length. The 12-to-6 comparison changes the number of patches and eligible training windows. The diagnostic design also examines policy timing, selected covariates, alignment and normalization. [Diagnostic summary](diagnosis/summary.csv)

## Original Competition Study vs. Current Reconstruction

The original team competition report and this later reconstruction are distinct studies. Some original inputs, exact training settings and aggregation details cannot be recovered. The present evaluation uses 31 historical test months and does not reproduce the original sensitivity experiment. The numerical results in this repository refer **only to the current reconstruction**. The original competition report, its tables (including Table 5), figures and historical results are not distributed.

## Limitations

The archived comparison covers 31 historical test months. This period informed the choice of the 12-month lookback, so the result is retrospective and still requires an independent holdout evaluation. Five seeds quantify initialization and training variation on the same series. The covariate benefit occurred in three of five paired runs. Coverage bias, release dates and revisions may affect the findings. The results are evidence about forecasting in this setting and do not establish causal effects.

## Repository Structure

| Path | Contents |
| --- | --- |
| `run.py`, `data_io.py`, `diagnose.py`, `upstream.py` | Forecasting pipeline, input alignment, diagnostics, and upstream verification |
| `config.json`, `examples/` | Historical settings and separate synthetic demo configuration |
| `data/`, `docs/` | Input contracts, provenance, methodology and release decisions |
| `scripts/`, `tests/` | Deterministic synthetic workflow and regression tests |
| `results/`, `results_12m/`, `diagnosis/` | Frozen aggregate tables for the current reconstruction; no row-level data |

## Installation and Quick Start

The prior Windows candidate report records Python 3.13.12 and CPU PyTorch 2.15.0 tests. This revision also has an offline compatibility check on Linux (see release status); a fresh pinned installation is not yet verified. Supply the authorized, exact four upstream files from the fixed commit. The program checks their SHA-256 values and stages them in a temporary import directory. Set `$Upstream` to the directory containing `models`, `layers`, and `utils`. [Installation and input preparation](docs/reproduction.md)

```powershell
python -m venv ../timexer-venv
$Python = "../timexer-venv/Scripts/python.exe"
$Upstream = Resolve-Path ../timexer-authorized-source
& $Python -m pip install torch==2.15.0 --index-url https://download.pytorch.org/whl/cpu
& $Python -m pip install -r requirements.txt
& $Python scripts/run_demo.py --upstream-dir $Upstream --output ../timexer-demo-output
```

For an offline data-pipeline and naive-benchmark demonstration (no upstream source or network access at runtime), use `python scripts/run_offline_demo.py --output ../timexer-offline-output` after installing NumPy, PyTorch and openpyxl. This is not a TimeXer training run. The full demo trains both groups on deterministic toy inputs. Its metrics and plots carry a synthetic label and are separate from the historical evidence.

## Reproduction Options

Use the offline synthetic demo for the data pipeline, or the full synthetic demo with authorized source for model training. Re-run the archived historical design with authorized, hash-matching input files. Alternatively, obtain documented public source series and report the resulting study as a new data vintage. [Reproduction guide](docs/reproduction.md) · [Synthetic demo](examples/README.md)

## Data Availability and Licensing

Historical inputs and third-party model files are kept outside the release artifacts. This repository includes source links, data contracts, checksums and aggregate results from the current reconstruction. No original competition results are included. Data redistribution terms depend on the source and vintage. [Data guide](data/README.md) · [Third-party notices](THIRD_PARTY_NOTICES.md) · [Release status](RELEASE_STATUS.md)

## References and Acknowledgements

- Yuxuan Wang et al., *TimeXer: Empowering Transformers for Time Series Forecasting with Exogenous Variables*, NeurIPS 2024. [Proceedings and citation](https://papers.nips.cc/paper_files/paper/2024/hash/0113ef4642264adc2e6924a3cbbdf532-Abstract-Conference.html)
- COMAP, *2025 ICM Problem F*. [Official statement](https://www.contest.comap.com/undergraduate/contests/mcm/contests/2025/problems/2025_ICM_Problem_F.pdf)
- VERIS Community Database and the U.S. Bureau of Labor Statistics unemployment rate via FRED. [VCDB](https://verisframework.org/vcdb) · [FRED UNRATE](https://fred.stlouisfed.org/series/UNRATE)
