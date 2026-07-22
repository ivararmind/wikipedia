from __future__ import annotations

import json
import re
import ssl
import unicodedata
import urllib.parse
import urllib.request
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import certifi


DEFAULT_API_URL = "https://is.wikipedia.org/w/api.php"
USER_AGENT = "iswiki-versions/0.1 (https://github.com/ivararmind/wikipedia)"


@dataclass(frozen=True)
class Page:
    pageid: int
    title: str


@dataclass(frozen=True)
class Revision:
    revid: int
    parentid: int | None
    timestamp: str
    user: str | None
    comment: str | None
    size: int | None
    sha1: str | None
    content: str


class MediaWikiClient:
    def __init__(self, api_url: str = DEFAULT_API_URL, user_agent: str = USER_AGENT) -> None:
        self.api_url = api_url
        self.user_agent = user_agent

    def random_page(self) -> Page:
        data = self._get_json(
            {
                "action": "query",
                "format": "json",
                "generator": "random",
                "grnnamespace": "0",
                "grnlimit": "1",
                "prop": "info",
            }
        )
        pages = data.get("query", {}).get("pages", {})
        if not pages:
            raise RuntimeError("MediaWiki API did not return a random page.")
        page_data = next(iter(pages.values()))
        return Page(pageid=int(page_data["pageid"]), title=str(page_data["title"]))

    def page_by_title(self, title: str) -> Page:
        data = self._get_json(
            {
                "action": "query",
                "format": "json",
                "titles": title,
                "prop": "info",
                "redirects": "1",
            }
        )
        pages = data.get("query", {}).get("pages", {})
        if not pages:
            raise RuntimeError(f"MediaWiki API did not return page info for {title!r}.")
        page_data = next(iter(pages.values()))
        if "missing" in page_data:
            raise ValueError(f"No Icelandic Wikipedia page found for title {title!r}.")
        return Page(pageid=int(page_data["pageid"]), title=str(page_data["title"]))

    def revisions(self, title: str, limit: int) -> list[Revision]:
        if limit < 1:
            raise ValueError("limit must be at least 1")

        revisions: list[Revision] = []
        continuation: dict[str, str] = {}

        while len(revisions) < limit:
            batch_limit = min(50, limit - len(revisions))
            params = {
                "action": "query",
                "format": "json",
                "formatversion": "2",
                "prop": "revisions",
                "titles": title,
                "rvlimit": str(batch_limit),
                "rvprop": "ids|timestamp|user|comment|size|sha1|content",
                "rvslots": "main",
                "rvdir": "older",
                **continuation,
            }
            data = self._get_json(params)
            pages = data.get("query", {}).get("pages", [])
            if not pages:
                break

            page_revisions = pages[0].get("revisions", [])
            revisions.extend(_parse_revision(item) for item in page_revisions)

            continuation = data.get("continue", {})
            if not continuation:
                break

        return revisions[:limit]

    def _get_json(self, params: dict[str, str]) -> dict[str, Any]:
        query = urllib.parse.urlencode(params)
        request = urllib.request.Request(
            f"{self.api_url}?{query}",
            headers={"User-Agent": self.user_agent},
        )
        context = ssl.create_default_context(cafile=certifi.where())
        with urllib.request.urlopen(request, timeout=30, context=context) as response:
            charset = response.headers.get_content_charset() or "utf-8"
            return json.loads(response.read().decode(charset))


def archive_page(
    client: MediaWikiClient,
    output_dir: Path,
    *,
    title: str | None = None,
    random: bool = False,
    limit: int = 5,
    version_number: int | None = None,
) -> Path:
    if random == (title is not None):
        raise ValueError("Choose exactly one of title or random.")
    if version_number is not None and version_number < 1:
        raise ValueError("version_number must be at least 1")

    page = client.random_page() if random else client.page_by_title(title or "")
    revisions = client.revisions(page.title, version_number or limit)
    selected_version_numbers = list(range(1, len(revisions) + 1))
    if version_number is not None:
        if len(revisions) < version_number:
            raise ValueError(
                f"Page {page.title!r} only has {len(revisions)} revisions; "
                f"version {version_number} is not available."
            )
        selected_indexes = sorted({0, version_number - 1})
        revisions = [revisions[index] for index in selected_indexes]
        selected_version_numbers = [index + 1 for index in selected_indexes]

    page_dir = output_dir / safe_filename(page.title)
    revisions_dir = page_dir / "revisions"
    revisions_dir.mkdir(parents=True, exist_ok=True)

    metadata = {
        "source": client.api_url,
        "page": {"pageid": page.pageid, "title": page.title},
        "revision_count": len(revisions),
        "selection": {
            "mode": "version_number" if version_number is not None else "limit",
            "requested_limit": limit if version_number is None else None,
            "requested_version_number": version_number,
        },
        "revisions": [
            {
                "version_number": selected_version_numbers[index],
                "revid": revision.revid,
                "parentid": revision.parentid,
                "timestamp": revision.timestamp,
                "user": revision.user,
                "comment": revision.comment,
                "size": revision.size,
                "sha1": revision.sha1,
                "file": f"revisions/{revision.timestamp}_{revision.revid}.wikitext".replace(":", "-"),
            }
            for index, revision in enumerate(revisions)
        ],
    }

    for revision, item in zip(revisions, metadata["revisions"], strict=True):
        (page_dir / item["file"]).write_text(revision.content, encoding="utf-8")

    (page_dir / "metadata.json").write_text(
        json.dumps(metadata, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    return page_dir


def safe_filename(value: str) -> str:
    ascii_value = (
        unicodedata.normalize("NFKD", value.strip()).encode("ascii", "ignore").decode("ascii")
    )
    normalized = re.sub(r"\s+", "_", ascii_value)
    cleaned = re.sub(r"[^0-9A-Za-z._-]+", "_", normalized)
    cleaned = re.sub(r"_+", "_", cleaned)
    return cleaned.strip("._") or "page"


def _parse_revision(raw: dict[str, Any]) -> Revision:
    slots = raw.get("slots", {})
    main_slot = slots.get("main", {}) if isinstance(slots, dict) else {}
    content = main_slot.get("content") or main_slot.get("*") or raw.get("*") or ""
    return Revision(
        revid=int(raw["revid"]),
        parentid=int(raw["parentid"]) if raw.get("parentid") is not None else None,
        timestamp=str(raw["timestamp"]),
        user=raw.get("user"),
        comment=raw.get("comment"),
        size=int(raw["size"]) if raw.get("size") is not None else None,
        sha1=raw.get("sha1"),
        content=str(content),
    )
