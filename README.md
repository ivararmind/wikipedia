# Icelandic Wikipedia Revision Fetcher

Fetch old versions of Icelandic Wikipedia pages using Python and the MediaWiki API.

## Quick Start

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e .
```

Fetch recent old versions for a random Icelandic Wikipedia article:

```bash
iswiki-versions --random --limit 5 --output data
```

Fetch versions for a specific page:

```bash
iswiki-versions --title "Ísland" --limit 10 --output data
```

Fetch only the newest version and one specific older version:

```bash
iswiki-versions --title "Ísland" --version-number 25 --output data
```

`--version-number 25` means the 25th revision counting backward from the newest
revision. The saved archive will contain version 1 and version 25.

The command writes:

- `metadata.json` with page details and revision metadata
- one `.wikitext` file per fetched revision

By default the tool uses `https://is.wikipedia.org/w/api.php`.

## Development

Run tests:

```bash
python -m unittest discover -s tests
```
