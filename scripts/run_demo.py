"""Run the official TimeXer pipeline on deterministic toy data."""

import argparse
import subprocess
import sys
import tempfile
from pathlib import Path

from generate_demo_data import generate


PROJECT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--upstream-dir", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True, help="A new synthetic-results directory.")
    args = parser.parse_args()
    output = args.output.resolve()
    if output.exists():
        parser.error("The output directory already exists. Choose a new path.")
    with tempfile.TemporaryDirectory(prefix="timexer-synthetic-") as scratch:
        source = Path(scratch) / "input"
        generate(source)
        result = subprocess.run([
            sys.executable, str(PROJECT / "run.py"),
            "--config", str(PROJECT / "examples" / "config.demo.json"),
            "--source-root", str(source), "--upstream-dir", str(args.upstream_dir.resolve()),
            "--output", str(output), "--ensemble-plot",
        ], check=False)
        return result.returncode


if __name__ == "__main__":
    raise SystemExit(main())
