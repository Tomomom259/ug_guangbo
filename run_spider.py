from __future__ import annotations

import argparse
from datetime import datetime
from pathlib import Path

from scrapy.cmdline import execute


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Run the CNR Uyghur Scrapy crawler.")
    parser.add_argument("--site-rules", default="config/site_rules.json", help="Path to site rules JSON.")
    parser.add_argument(
        "--output",
        default="output/ug_guangbo_corpus.jsonl",
        help="Path to the deduplicated JSONL output file.",
    )
    parser.add_argument(
        "--state-db",
        default="state/crawl_state.sqlite3",
        help="SQLite state database path for URL/exact/near-duplicate tracking.",
    )
    parser.add_argument(
        "--stats-output",
        default="output/ug_guangbo_stats.json",
        help="Path to crawl statistics JSON.",
    )
    parser.add_argument(
        "--jobdir",
        default="state/job",
        help="Scrapy JOBDIR path for resumable crawling.",
    )
    parser.add_argument(
        "--log-file",
        default="",
        help="Optional log file path. If omitted, run_spider.py creates one in logs/.",
    )
    parser.add_argument(
        "--obey-robots",
        choices=("true", "false"),
        default=None,
        help="Override ROBOTSTXT_OBEY for this run.",
    )
    return parser


def main() -> None:
    parser = build_parser()
    args, unknown = parser.parse_known_args()

    Path("logs").mkdir(parents=True, exist_ok=True)
    Path("output").mkdir(parents=True, exist_ok=True)
    Path("state").mkdir(parents=True, exist_ok=True)

    log_file = args.log_file
    if not log_file:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        log_file = f"logs/crawl_{timestamp}.log"

    command = [
        "scrapy",
        "crawl",
        "guangbo_uyghur",
        "-s",
        f"SITE_RULES_PATH={args.site_rules}",
        "-s",
        f"OUTPUT_JSONL_PATH={args.output}",
        "-s",
        f"STATE_DB_PATH={args.state_db}",
        "-s",
        f"STATS_OUTPUT_PATH={args.stats_output}",
        "-s",
        f"JOBDIR={args.jobdir}",
        "-s",
        f"LOG_FILE={log_file}",
    ]

    if args.obey_robots is not None:
        command.extend(["-s", f"ROBOTSTXT_OBEY={args.obey_robots}"])

    command.extend(unknown)
    execute(command)


if __name__ == "__main__":
    main()
