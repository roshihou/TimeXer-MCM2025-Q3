# Data provenance and frozen inputs

| Archived input | Verified scope and units | Retrieval or licensing status |
| --- | --- | --- |
| `VCDB_monthly_country_event_count.csv` | Country-by-month counts in the VCDB-derived local table. The `US` row supplies the target. The historical study uses 2009-01 to 2021-08. | VCDB upstream uses CC BY-SA 4.0. The snapshot, date field, filters, deduplication and aggregation of the local table are not fully documented. [Project](https://verisframework.org/vcdb) · [License](https://github.com/vz-risk/VCDB/blob/master/LICENSE.txt) |
| `GDP_Current._interpolated.xlsx` | Monthly-form worksheet, with quarterly anchors selected. The BEA `GDP` candidate uses billions of current dollars at a seasonally adjusted annual rate. | Early values match, but current values differ at some dates. Use an identified FRED/ALFRED vintage if rebuilding this covariate. [GDP](https://fred.stlouisfed.org/series/GDP) · [ALFRED GDP](https://alfred.stlouisfed.org/series?seid=GDP) |
| `International_users_US_interpolated.xlsx` | Monthly-form worksheet with annual anchors. The World Bank/FRED candidate is internet users per 100 people. | The current candidate differs from the workbook in some years. The World Bank page names a CC BY 4.0 license for its series. [World Bank](https://data.worldbank.org/indicator/IT.NET.USER.ZS?locations=US) · [FRED candidate](https://fred.stlouisfed.org/series/ITNETUSERP2USA) |
| `Education_Expense_family_interpolated_data.xlsx` | Monthly-form worksheet with annual anchors. The likely BEA candidate is annual education services personal consumption expenditure in billions of dollars, unadjusted. | The archived workbook and current published observations differ on some dates. This education expenditure proxy differs from the high-school graduation measure discussed in the original paper's sensitivity analysis. [FRED candidate](https://fred.stlouisfed.org/series/DTEDRC1A027NBEA) · [ALFRED vintage history](https://alfred.stlouisfed.org/series?seid=DTEDRC1A027NBEA) |
| `fred_unrate_2008_2021.csv` | BLS national unemployment rate `UNRATE`, monthly, seasonally adjusted percent. The local file spans 2008-01 to 2021-08. | Download the observations for that range, retain the `observation_date,UNRATE` columns and cite BLS and FRED. The series lists Public Domain: Citation Requested. The archived download date was 2026-12-06. [Series](https://fred.stlouisfed.org/series/UNRATE) · [CSV endpoints](https://fred.stlouisfed.org/graph/fredgraph.csv?id=UNRATE&cosd=2008-01-01&coed=2021-08-01) |

## Frozen input checksums

These SHA-256 values identify the five inputs used in the reconstructed experiments. Matching units and dates is insufficient for a bitwise match. An independently obtained vintage may differ even when drawn from the same published series.

| File | SHA-256 |
| --- | --- |
| `VCDB_monthly_country_event_count.csv` | `1cf08e58566926ffa80d197bb06c35b38cf6247779f232578eb6427eaa6ea973` |
| `GDP_Current._interpolated.xlsx` | `7f3736d3a1ab351f1e5694de4bfda584ede3a606eafc58c841d07a370c4a3007` |
| `International_users_US_interpolated.xlsx` | `e490a43d4753231a1ceeb5475c1ea7234acf06d9ff216030790ea793970a5b1a` |
| `Education_Expense_family_interpolated_data.xlsx` | `8ee2aacddd1e4088be488ce1ecc3ba65da40879e51b6c2a54ca29c150ac413d` |
| `fred_unrate_2008_2021.csv` | `e7168adbf29b8ce9e7dd44ad6607a83841080fce304377739fa08216f3f3d41c` |

If rebuilding from public inputs, document series IDs, vintage dates, release lags, any unit changes, the exact VCDB selection rules and the resulting hashes. Report refreshed-data results separately from the numerical archive. [Local input layout](../data/README.md) · [Third-party notices](../THIRD_PARTY_NOTICES.md)
