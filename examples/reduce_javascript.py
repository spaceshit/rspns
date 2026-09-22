"""Reduce a local JS file and report measured sizes without executing it."""
import argparse
from pathlib import Path
from time import perf_counter

from rspns import ReductionConfig, Summarizer, SummaryConfig


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--mode", choices=("conservative", "analysis"), default="conservative")
    parser.add_argument("--report", type=Path, help="Write the full diagnostic JSON report")
    args = parser.parse_args()
    paths = [args.input, args.output] + ([args.report] if args.report else [])
    if len({p.resolve() for p in paths}) != len(paths):
        parser.error("input, output and report must be different files")
    source = args.input.read_bytes()
    started = perf_counter()
    result = Summarizer(SummaryConfig(reduction=ReductionConfig(
        javascript_mode=args.mode,
    ))).summarize_result(source, content_type="javascript")
    output = result.content.encode("utf-8")
    args.output.write_bytes(output)
    if args.report:
        args.report.write_text(result.to_report_json(), encoding="utf-8")
    reduction = 100 * (1 - len(output) / len(source)) if source else 0
    print(f"{len(source):,} -> {len(output):,} bytes ({reduction:.2f}% reduction), {perf_counter() - started:.2f}s")
    for warning in result.warnings:
        print(f"Warning: {warning}")


if __name__ == "__main__":
    main()
