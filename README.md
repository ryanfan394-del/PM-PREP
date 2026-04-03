# Web Scalper

A lightweight **web scraper CLI** that fetches a URL and outputs structured JSON containing page metadata, links, and a short text snippet.

## Features

- Scrapes a page and prints JSON
- Extracts:
  - final URL after redirects
  - HTTP status code
  - content type
  - page title
  - up to N links
  - short text snippet
- Respects `robots.txt` by default
- Optional `--ignore-robots` override

## Usage

```bash
python3 web_scalper.py "https://example.com"
```

With options:

```bash
python3 web_scalper.py "https://example.com" \
  --max-links 10 \
  --timeout 5 \
  --output result.json
```

Ignore robots policy (not recommended unless you have permission):

```bash
python3 web_scalper.py "https://example.com" --ignore-robots
```

## Output example

```json
{
  "url": "https://example.com",
  "final_url": "https://example.com/",
  "status": 200,
  "content_type": "text/html",
  "title": "Example Domain",
  "text_snippet": "Example Domain This domain is for use in illustrative examples...",
  "links": [
    "https://www.iana.org/domains/example"
  ]
}
```
