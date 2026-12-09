# Methodology

## Target and information set

Let $y_t$ denote the number of U.S. events recorded by VCDB in calendar month $t$. For a covariate with observations $x_{j,s}$, the default historical alignment is

$$
u_j(t) = x_{j,s^*}, \qquad s^* = \max \{ s \mathrel{:} s + \ell_j \le t \},
$$

Here $s$ runs over the relevant quarterly, annual or monthly anchors and $\ell_j$ is the configured lag. This assumes a series can be used when its assigned availability month is reached. Workbook anchors and revised source vintages may differ from what was known at the historical date. The target reporting delay was not measured.

## Sliding windows and scaling

For target month $t$, build $X_t$ from rows $t-L$ through $t-1$, with the target in the rightmost column. The baseline tensor has one input series and the add group has five. In both cases, month of year is passed separately as `(month − 1) / 11 − 0.5`. At $L=12$, a batch has data shape `[B, 12, 1]` or `[B, 12, 5]`, calendar shape `[B, 12, 1]`, and model output shape `[B, 1, 1]`. The default rolling test uses previous actual observations as each month becomes observable. The protocol trains once per group and seed, then evaluates 31 historical forecast origins.

Each column is standardized with the mean and population standard deviation fitted on the training block. A constant training column uses scale 1. With `use_norm=true`, the official model also normalizes each input window internally and reverses this transform on its target forecast. The local code reverses the training-block transform to score in incident counts. `diagnose.py` toggles the official within-window normalization while retaining the external training-block scaling.

## Official model boundary

The two experimental modes use the same single-target branch of the pinned official model. It embeds target patches and a global token, then uses cross-attention to integrate historical covariate and calendar tokens. With covariates absent, the calendar token remains. Training applies Adam to squared loss on the standardized target, and validation MSE selects weights with early stopping. The publication candidate reuses the exact official files supplied by the user. [TimeXer Figure 2 and Section 3](https://papers.nips.cc/paper_files/paper/2024/hash/0113ef4642264adc2e6924a3cbbdf532-Abstract-Conference.html)

## Score definitions

$$
\mathrm{MSE}=\frac{1}{T}\sum_{t=1}^{T}(\hat y_t-y_t)^2,\qquad
\mathrm{MAE}=\frac{1}{T}\sum_{t=1}^{T}|\hat y_t-y_t|.
$$

The main comparison averages the five run-level MSEs per group. Ensemble MSE evaluates the date-by-date mean forecast. The last-observation benchmark uses the preceding observed count as its forecast at every origin. `LastValueTimeXer` in the diagnostic code is a distinct learned correction experiment. It adds the model's prediction to the last target in standardized units.

The 24/6, 12/3, and 6/3 lookback/patch comparisons change shape and training window counts. Same-window group comparisons hold these settings fixed. The retrospective configuration choice and short shared test period constrain the inference. [Archived results](experiment_results.md)
