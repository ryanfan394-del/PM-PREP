#!/usr/bin/env python3
"""Web Scalper (safe web scraper) CLI.

Features:
- Optional robots.txt compliance (enabled by default)
- URL metadata extraction
- Link extraction
- Basic visible-text snippet extraction
- JSON output to stdout or file
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import dataclass
from html.parser import HTMLParser
from typing import List, Optional
from urllib import parse, request, robotparser


DEFAULT_USER_AGENT = "WebScalper/1.0 (+https://example.local)"


class LinkParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.links: List[str] = []
        self._in_script = False
        self._in_style = False
        self.text_chunks: List[str] = []

    def handle_starttag(self, tag: str, attrs) -> None:
        tag_lower = tag.lower()
        if tag_lower == "script":
            self._in_script = True
        if tag_lower == "style":
            self._in_style = True

        if tag_lower == "a":
            for key, value in attrs:
                if key.lower() == "href" and value:
                    self.links.append(value)

    def handle_endtag(self, tag: str) -> None:
        tag_lower = tag.lower()
        if tag_lower == "script":
            self._in_script = False
        if tag_lower == "style":
            self._in_style = False

    def handle_data(self, data: str) -> None:
        if self._in_script or self._in_style:
            return
        cleaned = data.strip()
        if cleaned:
            self.text_chunks.append(cleaned)


@dataclass
class ScalperResult:
    url: str
    final_url: str
    status: Optional[int]
    content_type: str
    title: Optional[str]
    text_snippet: str
    links: List[str]


class WebScalper:
    def __init__(
        self,
        user_agent: str = DEFAULT_USER_AGENT,
        timeout: float = 10.0,
        respect_robots: bool = True,
    ) -> None:
        self.user_agent = user_agent
        self.timeout = timeout
        self.respect_robots = respect_robots

    def _can_fetch(self, url: str) -> bool:
        if not self.respect_robots:
            return True

        parsed = parse.urlparse(url)
        robots_url = parse.urlunparse((parsed.scheme, parsed.netloc, "/robots.txt", "", "", ""))
        rp = robotparser.RobotFileParser()
        rp.set_url(robots_url)

        try:
            rp.read()
            return rp.can_fetch(self.user_agent, url)
        except Exception:
            # If robots cannot be fetched, default to disallow for safer behavior.
            return False

    def fetch(self, url: str, max_links: int = 25) -> ScalperResult:
        if not self._can_fetch(url):
            raise PermissionError(f"Blocked by robots.txt policy or unable to verify robots policy: {url}")

        req = request.Request(url, headers={"User-Agent": self.user_agent})
        with request.urlopen(req, timeout=self.timeout) as resp:  # nosec B310
            body_bytes = resp.read()
            content_type = resp.headers.get("Content-Type", "")
            status = getattr(resp, "status", 200)
            final_url = resp.geturl()

        decoded = body_bytes.decode("utf-8", errors="replace")
        parser = LinkParser()
        parser.feed(decoded)

        title_match = re.search(r"<title[^>]*>(.*?)</title>", decoded, flags=re.IGNORECASE | re.DOTALL)
        title = None
        if title_match:
            title = re.sub(r"\s+", " ", title_match.group(1)).strip()

        snippet = " ".join(parser.text_chunks)
        snippet = re.sub(r"\s+", " ", snippet).strip()
        snippet = snippet[:500]

        normalized_links = []
        for link in parser.links:
            absolute = parse.urljoin(final_url, link)
            normalized_links.append(absolute)

        return ScalperResult(
            url=url,
            final_url=final_url,
            status=status,
            content_type=content_type,
            title=title,
            text_snippet=snippet,
            links=normalized_links[:max_links],
        )


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Web Scalper: scrape a web page to JSON output.")
    parser.add_argument("url", help="Target URL to scrape")
    parser.add_argument("--max-links", type=int, default=25, help="Maximum links to return (default: 25)")
    parser.add_argument("--timeout", type=float, default=10.0, help="HTTP timeout in seconds")
    parser.add_argument("--user-agent", default=DEFAULT_USER_AGENT, help="HTTP User-Agent")
    parser.add_argument(
        "--ignore-robots",
        action="store_true",
        help="Ignore robots.txt checks (use responsibly)",
    )
    parser.add_argument("--output", help="Optional path to write JSON result")
    return parser


def main() -> int:
    args = build_parser().parse_args()
    scalper = WebScalper(
        user_agent=args.user_agent,
        timeout=args.timeout,
        respect_robots=not args.ignore_robots,
    )

    try:
        result = scalper.fetch(args.url, max_links=args.max_links)
    except Exception as exc:
        print(json.dumps({"error": str(exc), "url": args.url}, indent=2), file=sys.stderr)
        return 1

    payload = {
        "url": result.url,
        "final_url": result.final_url,
        "status": result.status,
        "content_type": result.content_type,
        "title": result.title,
        "text_snippet": result.text_snippet,
        "links": result.links,
    }

    rendered = json.dumps(payload, indent=2)
    if args.output:
        with open(args.output, "w", encoding="utf-8") as f:
            f.write(rendered + "\n")
    else:
        print(rendered)

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
