#!/usr/bin/env python3
"""
compare_exr.py — EXR diff utility for icygine golden-image regression tests.

Usage:
    compare_exr.py REFERENCE TEST [--tolerance T] [--metric relmse|flip|both]
                                  [--out-diff DIFF.exr] [--quiet]

Exits 0 if all metrics are within tolerance, 1 otherwise. On failure, when
--out-diff is provided, writes a false-color diff image.

This is a skeleton. It will be fleshed out when the golden test harness comes online;
see `tests/golden/`. Until then, this file documents the interface the test runner
relies on so the contract is reviewable.
"""

from __future__ import annotations

import argparse
import sys
from dataclasses import dataclass


# Loader chosen at implementation time. Candidates: OpenEXR + Imath bindings, tinyexr's
# Python wrapper, or imageio with the OpenEXR plugin. Selection is deferred to the
# implementation pass so dependency choice can be revisited then.
def load_exr(path: str):
    """Return an HxWxC float32 ndarray for the EXR at `path`. Raises on missing/corrupt file."""
    raise NotImplementedError("EXR loader to be implemented during golden-test bring-up")


@dataclass
class DiffResult:
    relmse: float
    flip: float
    width: int
    height: int
    passed: bool


def compute_relmse(ref, test) -> float:
    """Relative mean squared error: mean(((ref-test)^2) / (ref^2 + eps))."""
    raise NotImplementedError


def compute_flip(ref, test) -> float:
    """FLIP perceptual error (Andersson et al. 2020). Stand-in until adopted."""
    raise NotImplementedError


def write_diff_exr(out_path: str, ref, test) -> None:
    """Write a false-color diff to `out_path` for failure triage."""
    raise NotImplementedError


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description="Compare two EXR images for golden-test regression.")
    parser.add_argument("reference", help="Path to the reference (golden) EXR.")
    parser.add_argument("test", help="Path to the test (newly rendered) EXR.")
    parser.add_argument("--tolerance", type=float, default=1e-3,
                        help="Pass threshold; metric-specific.")
    parser.add_argument("--metric", choices=["relmse", "flip", "both"], default="both",
                        help="Which metric(s) to evaluate.")
    parser.add_argument("--out-diff", default=None,
                        help="If failure, write a false-color diff EXR to this path.")
    parser.add_argument("--quiet", action="store_true",
                        help="Suppress per-pixel summary output; print only PASS/FAIL.")

    args = parser.parse_args(argv)

    ref = load_exr(args.reference)
    test = load_exr(args.test)

    if ref.shape != test.shape:
        print(f"FAIL: shape mismatch — reference {ref.shape} vs test {test.shape}", file=sys.stderr)
        return 1

    relmse = compute_relmse(ref, test) if args.metric in ("relmse", "both") else 0.0
    flip = compute_flip(ref, test) if args.metric in ("flip", "both") else 0.0

    passed = (relmse <= args.tolerance) and (flip <= args.tolerance)

    if not args.quiet:
        print(f"relMSE = {relmse:.6g}    FLIP = {flip:.6g}    tolerance = {args.tolerance:.6g}")
    print("PASS" if passed else "FAIL")

    if not passed and args.out_diff:
        write_diff_exr(args.out_diff, ref, test)

    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
