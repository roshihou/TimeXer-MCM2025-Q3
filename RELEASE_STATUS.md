# Release scope and verification status

**Local final package — owner confirmed the content scope; no remote upload or public visibility change has been performed.**

The maintainer confirmed publishing rights for the included local adaptation code and disclosure rights for the current reconstructed study and its aggregate results. This confirmation does not grant rights to the official TimeXer source, raw historical data or original competition paper. All are excluded, including the original paper's historical result numbers. No open-source license has been selected.

The planned repository is `https://github.com/roshihou/TimeXer-MCM2025-Q3`; its existence, visibility and history remain unverified. The owner retains separate control over repository creation, Git commits, upload and public visibility.

## Verification scope

The prior Windows acceptance report recorded 17 passing tests and 48 synthetic predictions using Python 3.13.12, CPU PyTorch 2.15.0 and checked upstream files. The later Linux compatibility check used Python 3.13.5 and CPU PyTorch 2.10.0: 20 tests (19 passed, one official-source-dependent skip) and 12 synthetic last-observation forecasts. The three restored aggregate tables match the frozen version B byte for byte. No official model was executed in the Linux check. A clean environment was created but the pinned torch package could not be installed from the accessible CPU index, so a fresh pinned installation remains unverified.

See [reproduction](docs/reproduction.md) for the source-free offline demo and the conditional official-model demo. The latter requires lawfully obtained exact upstream files. No upstream license has been independently established for the pinned revision; this package neither redistributes the upstream implementation nor grants permission to use it.

The raw historical inputs, real row-level predictions, real-data charts, original competition paper and its numbers, upstream files, internal audit materials and runtime artifacts are deliberately not included. Historical research results are retrospective; the naive baseline remains stronger.
