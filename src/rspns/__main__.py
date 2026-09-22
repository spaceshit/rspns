"""Command-line interface: python -m rspns FILE."""
from __future__ import annotations

import argparse
from pathlib import Path
import sys

from . import ReductionConfig, Summarizer, SummaryConfig


def main(argv=None):
    parser = argparse.ArgumentParser(description="Print the summarized file in its original format.")
    parser.add_argument("file", type=Path, help="HTML, JavaScript, JSON, XML or text file")
    parser.add_argument(
        "--js-mode", choices=("conservative", "analysis"), default="conservative",
        help="JavaScript reduction mode; analysis omits likely libraries (not for execution)",
    )
    args = parser.parse_args(argv)
    formats = {".html": "html", ".htm": "html", ".js": "javascript",
               ".mjs": "javascript", ".cjs": "javascript", ".json": "json", ".xml": "xml"}
    try:
        result = Summarizer(SummaryConfig(reduction=ReductionConfig(
            javascript_mode=args.js_mode,
        ))).summarize_result(args.file.read_bytes(), content_type=formats.get(args.file.suffix.lower(), "auto"))
        if result.format == "binary" or result.detection["fallback"] == "binary":
            raise ValueError("Binary files cannot be summarized as text")
    except (OSError, ValueError) as exc:
        print(f"rspns: {exc}", file=sys.stderr)
        return 1
    for warning in result.warnings:
        print(f"rspns: warning: {warning}", file=sys.stderr)
    # No metadata or extra newline: redirection saves exactly the reduced body.
    sys.stdout.write(result.content)
    return 0


if __name__ == "__main__":
    sys.exit(main())
