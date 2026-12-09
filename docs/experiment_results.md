# Historical results and interpretation

The frozen benchmark is a one-month-ahead historical comparison on 31 test months, from February 2019 to August 2021. In the audited archive, test MSE and MAE were independently recalculated from 3,565 records across the two main runs and the diagnostic table. This release copies the aggregate numeric tables byte for byte. Row-level true observations and curves remain in the research archive.

| Forecast description | Mean across five seed MSEs | Minimum seed MSE | Ensemble MSE | Mean across five seed MAEs |
| --- | ---: | ---: | ---: | ---: |
| 12-month TimeXer, target history and calendar | 20.6374 | 18.1647 | 18.9361 | 3.4128 |
| 12-month TimeXer, same plus four covariates | 19.4919 | 15.6833 | 17.7964 | 3.3593 |

The mean MSE fell **5.55%** inside this configuration. Three of five paired seeds improved (`15`, `77`, `123`). Using seed `2021` solely because it had the best validation loss gives test MSE **18.1647** and **18.2324** for the two groups. These values represent one run each. The ensemble values are errors of averaged forecasts, not averages of test errors.

Last observation achieved **MSE 15.2258** and **MAE 2.8387**, below the current TimeXer group's errors. The 24-month reference has mean test MSE **25.4579 / 26.5125**, and the 6-month diagnostic **18.3083 / 18.9284**. The 24-to-12 change also alters patch length from 6 months to 3 months, and the 12-to-6 change alters token count and the number of training windows. This limits attribution of the change to a single parameter. [24-month archive](../results/summary.csv) · [12-month archive](../results_12m/summary.csv) · [Diagnostics](../diagnosis/summary.csv)

The original competition report and the current reconstruction are separate studies. The exact original inputs, training choices and aggregation rules remain partly unresolved. Its numerical results, tables, figures and sensitivity experiment are outside the scope of this release.

The same test dates informed the choice of the 12-month configuration, although the period is chronologically after train and validation. Treat the results as retrospective. Each seed evaluated the same series, so the five results capture training variation rather than independent test periods. The observed change is about predictive accuracy in this design.
