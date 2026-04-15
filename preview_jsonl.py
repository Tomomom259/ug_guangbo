from __future__ import annotations

import argparse
import json
import textwrap
from pathlib import Path


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Render JSONL samples into a readable multiline preview file."
    )
    parser.add_argument(
        "--input",
        default="output/ug_guangbo_corpus.jsonl",
        help="Input JSONL path.",
    )
    parser.add_argument(
        "--output",
        default="output/ug_guangbo_corpus.preview.txt",
        help="Output preview text path.",
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=20,
        help="Maximum number of records to render.",
    )
    parser.add_argument(
        "--width",
        type=int,
        default=100,
        help="Wrap width for title/content.",
    )
    return parser


def wrap_block(text: str, width: int) -> str:
    text = (text or "").strip()
    if not text:
        return ""
    return "\n".join(
        textwrap.fill(
            paragraph,
            width=width,
            break_long_words=False,
            break_on_hyphens=False,
        )
        for paragraph in text.splitlines()
        if paragraph.strip()
    )


def render_record(index: int, record: dict, width: int) -> str:
    title = wrap_block(record.get("title", ""), width)
    extracted_text = wrap_block(record.get("extracted_text", ""), width)
    cleaned_text = wrap_block(record.get("cleaned_text", ""), width)
    return "\n".join(
        [
            "=" * width,
            f"Sample: {index}",
            f"URL: {record.get('url', '')}",
            f"Normalized URL: {record.get('normalized_url', '')}",
            f"Publish Time: {record.get('publish_time', '')}",
            f"Extracted Text Length: {len(record.get('extracted_text', ''))}",
            f"Cleaned Text Length: {len(record.get('cleaned_text', ''))}",
            "",
            "Title:",
            title,
            "",
            "Extracted Text:",
            extracted_text,
            "",
            "Cleaned Text:",
            cleaned_text,
            "",
        ]
    )


def main() -> None:
    args = build_parser().parse_args()
    input_path = Path(args.input)
    output_path = Path(args.output)

    if not input_path.exists():
        raise FileNotFoundError(f"Input JSONL not found: {input_path}")

    output_path.parent.mkdir(parents=True, exist_ok=True)

    rendered_blocks: list[str] = []
    with input_path.open("r", encoding="utf-8") as infile:
        for index, line in enumerate(infile, start=1):
            if index > args.limit:
                break
            line = line.strip()
            if not line:
                continue
            record = json.loads(line)
            rendered_blocks.append(render_record(index, record, args.width))

    output_path.write_text("\n".join(rendered_blocks), encoding="utf-8")
    print(f"Preview written to: {output_path}")


if __name__ == "__main__":
    main()
