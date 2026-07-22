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

The command writes:

- `metadata.json` with page details and revision metadata
- one `.wikitext` file per fetched revision

By default the tool uses `https://is.wikipedia.org/w/api.php`.

## Development

Run tests:

```bash
python -m unittest discover -s tests
```
