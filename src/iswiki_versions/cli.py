from __future__ import annotations

import argparse
from pathlib import Path

from .api import DEFAULT_API_URL, MediaWikiClient, archive_page


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Fetch old versions of Icelandic Wikipedia pages."
    )
    selection = parser.add_mutually_exclusive_group(required=True)
    selection.add_argument("--random", action="store_true", help="fetch a random article")
    selection.add_argument("--title", help="fetch a specific article by title")
    revision_selection = parser.add_mutually_exclusive_group()
    revision_selection.add_argument(
        "--limit",
        type=int,
        default=5,
        help="number of revisions to fetch",
    )
    revision_selection.add_argument(
        "--version-number",
        type=int,
        help="save the newest revision and revision number X, counting backward from newest",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=Path("data"),
        help="directory where the archive should be written",
    )
    parser.add_argument("--api-url", default=DEFAULT_API_URL, help=argparse.SUPPRESS)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    client = MediaWikiClient(api_url=args.api_url)
    page_dir = archive_page(
        client,
        args.output,
        title=args.title,
        random=args.random,
        limit=args.limit,
        version_number=args.version_number,
    )
    print(f"Wrote archive to {page_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
