# Release candidate change log

The only implementation baseline was the audited portable version B. The original archive is kept separately. `config.json` and `requirements.txt` remain byte-for-byte copies, and the three historical summary CSV files are byte-for-byte copies of the current reconstruction archives. Historical training was outside this acceptance run.

| File or function | Engineering change | Effect on historical calculations | Acceptance evidence |
| --- | --- | --- | --- |
| `data_io.py` | More precise missing-file messages and basename-only provenance for data outside the project. | No change to parsing, alignment, values or source hashes. | Both data treatments compared with version B on authorized frozen inputs. Unit tests check monthly coverage, lag boundaries and project-relative paths. |
| `run.py` scaling helper | Extracted the existing training-block mean, standard deviation, and transform into `standardize_from_training()`. | Same operations and data types. | Standalone scaling tests and comparison of candidate preprocessing with B. |
| `run.py` CLI, metadata and plots | Added authorized upstream directory argument, scrubbed external input paths, and labeled synthetic output. | No change to historical groups, dates, windows, training or metric formulas. Synthetic plot banner is conditional. | CLI demo completes both groups and produces predictions, metadata, summary and both figures. |
| `upstream.py` | Reads user-supplied exact files, verifies the four existing pins and installs only matching bytes with empty initializers in an isolated temporary directory. | Official TimeXer file bytes and commit are unchanged. | Missing and mismatched bytes are rejected. Official forward test checks both groups and the calendar path. |
| `diagnose.py` | Added config and source overrides with fixed-upstream staging, plus per-run inputs, versions and scenario settings in metadata. | The list of historical cases, objective, aggregations and optimizer are unchanged. | The independent synthetic diagnostic completes two scenarios through a worker process. Historical aggregate table remains a byte-for-byte archive. |
| `examples/`, `scripts/`, `tests/` | Added an independent synthetic workflow and a `unittest` suite. | Synthetic schedule and data have their own configuration and output markers. | All local tests passed with authorized official source; see the evidence in the local acceptance record. |
| `.gitignore`, docs, aggregate results | Added defensive ignore rules, publication documentation and an explicit file allowlist at build time. | Archived values and their scope are unchanged. | File tree and archive hashes are checked against the allowlist, and candidate paths and data exposure are reviewed. |

## Command 3 conditional release review

The conditional review initially held historical numbers outside the package. Core model and historical configuration are unchanged. Added source-free offline demo and targeted regression tests; tightened ignore rules and documented separate authorization gates. The original Windows acceptance claims refer to the earlier candidate, not a fresh installation.

## Final release preparation

Following the maintainer's confirmation of local-code publishing rights and current reconstruction result disclosure rights, the three aggregate tables and corresponding results discussion have been restored without altering numerical values. The original competition paper and its historical numbers remain excluded. No computational code or research configuration changed during this final packaging step. The repository is not yet uploaded; no new software license has been granted.
