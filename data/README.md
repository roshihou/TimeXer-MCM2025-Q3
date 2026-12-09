# Historical input layout

The historical configuration expects the following file layout when supplied by a reader who has legitimate access. The release candidate ships the contract and source checksums. Set `--source-root` or edit a copy of the config to supply authorized inputs elsewhere.

```text
data/
  source/
    VCDB_monthly_country_event_count.csv
    GDP_Current._interpolated.xlsx
    International_users_US_interpolated.xlsx
    Education_Expense_family_interpolated_data.xlsx
  fred_unrate_2008_2021.csv
```

- The VCDB-derived table is read as GB18030 with `Country`, `Total Events`, and dated `Mon-YY` columns. Keep the unique `US` row and preserve zero versus missing values.
- The three historic workbooks expose `Date` and `Linear Interpolation` on their active sheet. The config selects the quarter or year start anchor months for lagged alignment.
- The FRED file uses UTF-8 with `observation_date` and `UNRATE`, with monthly US seasonally adjusted percent observations.

The [provenance guide](../docs/data_provenance.md) records the five historical input SHA-256 values, links, and publication conditions. For a locally runnable example without the historical files, use the [synthetic demo](../examples/README.md).
