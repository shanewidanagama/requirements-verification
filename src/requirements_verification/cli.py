from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .analysis.report import build_report, report_to_json, report_to_summary
from .evals import render_eval_summary, run_eval_suite
from .parsers import load_requirements, load_sources
from .server import serve


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="reqverify")
    subparsers = parser.add_subparsers(dest="command", required=True)

    analyze_parser = subparsers.add_parser("analyze", help="Analyze requirements quality and implementation coverage.")
    analyze_parser.add_argument("--requirements", "-r", action="append", required=True, help="JSON, CSV, or Markdown requirements file.")
    analyze_parser.add_argument("--source", "-s", action="append", default=[], help="Source file or directory to inspect.")
    analyze_parser.add_argument("--policy", default="canada_bank", help="Policy pack name.")
    analyze_parser.add_argument("--format", choices=["json", "summary"], default="json")
    analyze_parser.add_argument("--output", "-o", help="Write report to a file.")
    analyze_parser.add_argument("--fail-under", type=int, default=0, help="Fail when min quality/coverage score is below this value.")
    analyze_parser.add_argument("--previous-report", help="Previous JSON report for PA trend metrics.")

    metrics_parser = subparsers.add_parser("metrics", help="Summarize PA adoption and defect metrics from a report.")
    metrics_parser.add_argument("report", help="JSON report produced by reqverify analyze.")

    eval_parser = subparsers.add_parser("eval", help="Run an evaluation suite.")
    eval_parser.add_argument("suite", help="Path to an eval suite JSON file.")
    eval_parser.add_argument("--format", choices=["json", "summary"], default="summary")

    serve_parser = subparsers.add_parser("serve", help="Run the local HTTP API.")
    serve_parser.add_argument("--host", default="127.0.0.1")
    serve_parser.add_argument("--port", type=int, default=8765)

    args = parser.parse_args(argv)
    if args.command == "serve":
        serve(args.host, args.port)
        return 0
    if args.command == "metrics":
        report = json.loads(Path(args.report).read_text(encoding="utf-8"))
        print(report_to_summary(report))
        return 0
    if args.command == "eval":
        result = run_eval_suite(args.suite)
        if args.format == "json":
            print(json.dumps(result, indent=2, sort_keys=True))
        else:
            print(render_eval_summary(result))
        return 0 if result["passed"] else 2
    if args.command == "analyze":
        previous_report = None
        if args.previous_report:
            previous_report = json.loads(Path(args.previous_report).read_text(encoding="utf-8"))
        report = build_report(
            load_requirements(args.requirements),
            load_sources(args.source),
            policy_pack=args.policy,
            fail_under=args.fail_under,
            previous_report=previous_report,
        )
        rendered = report_to_summary(report) if args.format == "summary" else report_to_json(report)
        if args.output:
            Path(args.output).write_text(rendered + "\n", encoding="utf-8")
        else:
            print(rendered)
        return 0 if report["summary"]["passed"] else 2
    return 1


if __name__ == "__main__":
    sys.exit(main())
