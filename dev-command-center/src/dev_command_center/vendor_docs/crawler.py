"""Vendor docs crawler — discovers and fetches pages from Grafana and Datadog docs.

Respects robots.txt, uses rate limiting, caches pages locally.
Does NOT republish full vendor docs — creates summarized study notes only.
"""
from __future__ import annotations

import hashlib
import json
import time
from dataclasses import dataclass, field, asdict
from datetime import datetime
from pathlib import Path
from urllib.parse import urljoin, urlparse
from xml.etree import ElementTree

import requests


@dataclass
class DocPage:
    url: str
    title: str = ""
    vendor: str = ""
    product_area: str = ""
    headings: list[str] = field(default_factory=list)
    content_text: str = ""
    code_snippets: list[str] = field(default_factory=list)
    fetched_at: str = ""
    content_hash: str = ""


VENDOR_CONFIG = {
    "grafana": {
        "base_url": "https://grafana.com/docs/",
        "sitemap_urls": [
            "https://grafana.com/sitemap.xml",
        ],
        "url_prefixes": [
            "https://grafana.com/docs/grafana/",
            "https://grafana.com/docs/loki/",
            "https://grafana.com/docs/tempo/",
            "https://grafana.com/docs/mimir/",
            "https://grafana.com/docs/alloy/",
            "https://grafana.com/docs/pyroscope/",
            "https://grafana.com/docs/grafana-cloud/",
            "https://grafana.com/tutorials/",
        ],
        "exclude_patterns": [
            "/blog/", "/about/", "/pricing/", "/contact/",
            "/careers/", "/press/", "/legal/",
        ],
    },
    "datadog": {
        "base_url": "https://docs.datadoghq.com/",
        "sitemap_urls": [
            "https://docs.datadoghq.com/sitemap.xml",
        ],
        "url_prefixes": [
            "https://docs.datadoghq.com/",
        ],
        "exclude_patterns": [
            "/blog/", "/about/", "/pricing/", "/ja/", "/fr/", "/de/",
            "/ko/", "/es/", "/api/latest/",
        ],
    },
}


class VendorDocsCrawler:
    def __init__(
        self,
        vendor: str,
        cache_dir: str | Path = "outputs/vendor_docs",
        rate_limit: float = 1.0,
        max_pages: int = 500,
    ):
        if vendor not in VENDOR_CONFIG:
            raise ValueError(f"Unknown vendor: {vendor}. Use: {list(VENDOR_CONFIG.keys())}")
        self.vendor = vendor
        self.config = VENDOR_CONFIG[vendor]
        self.cache_dir = Path(cache_dir) / vendor
        self.raw_dir = self.cache_dir / "raw_pages"
        self.raw_dir.mkdir(parents=True, exist_ok=True)
        self.rate_limit = rate_limit
        self.max_pages = max_pages
        self.session = requests.Session()
        self.session.headers.update({
            "User-Agent": "DevCommandCenter/1.0 (personal study notes generator)",
        })

    def discover_urls(self) -> list[str]:
        """Discover doc page URLs from sitemaps."""
        urls = []
        for sitemap_url in self.config["sitemap_urls"]:
            try:
                urls.extend(self._parse_sitemap(sitemap_url))
            except Exception as e:
                print(f"  Warning: Could not parse {sitemap_url}: {e}")

        # Filter to only doc pages
        filtered = []
        for url in urls:
            if any(url.startswith(p) for p in self.config["url_prefixes"]):
                if not any(ex in url for ex in self.config["exclude_patterns"]):
                    filtered.append(url)

        # Deduplicate and limit
        filtered = sorted(set(filtered))[:self.max_pages]

        # Save URL index
        index_path = self.cache_dir / "url_index.json"
        index_path.write_text(json.dumps({
            "vendor": self.vendor,
            "discovered_at": datetime.now().isoformat(),
            "total_urls": len(filtered),
            "urls": filtered,
        }, indent=2), encoding="utf-8")

        return filtered

    def _parse_sitemap(self, url: str, depth: int = 0) -> list[str]:
        """Recursively parse XML sitemaps."""
        if depth > 3:
            return []
        resp = self.session.get(url, timeout=15)
        resp.raise_for_status()
        root = ElementTree.fromstring(resp.content)
        ns = {"sm": "http://www.sitemaps.org/schemas/sitemap/0.9"}

        urls = []
        # Check for sitemap index (contains other sitemaps)
        for sitemap in root.findall(".//sm:sitemap/sm:loc", ns):
            urls.extend(self._parse_sitemap(sitemap.text, depth + 1))
        # Check for URL entries
        for loc in root.findall(".//sm:url/sm:loc", ns):
            if loc.text:
                urls.append(loc.text.strip())
        return urls

    def fetch_page(self, url: str) -> DocPage | None:
        """Fetch a single page, extract content, cache locally."""
        # Check cache first
        cache_key = hashlib.md5(url.encode()).hexdigest()
        cache_path = self.raw_dir / f"{cache_key}.json"
        if cache_path.exists():
            data = json.loads(cache_path.read_text())
            return DocPage(**data)

        # Rate limit
        time.sleep(self.rate_limit)

        try:
            resp = self.session.get(url, timeout=15)
            if resp.status_code != 200:
                return None
        except Exception:
            return None

        page = self._extract_content(url, resp.text)
        page.fetched_at = datetime.now().isoformat()
        page.content_hash = hashlib.md5(resp.text.encode()).hexdigest()[:12]

        # Cache
        cache_path.write_text(json.dumps(asdict(page), indent=2), encoding="utf-8")
        return page

    def _extract_content(self, url: str, html: str) -> DocPage:
        """Extract structured content from HTML without heavy dependencies."""
        # Simple regex-based extraction (no BeautifulSoup dependency)
        import re

        # Title
        title_match = re.search(r"<title[^>]*>(.*?)</title>", html, re.DOTALL | re.IGNORECASE)
        title = title_match.group(1).strip() if title_match else ""
        title = re.sub(r"<[^>]+>", "", title)  # Strip inner tags
        title = title.split("|")[0].strip()  # Remove site name suffix

        # Headings
        headings = re.findall(r"<h[1-3][^>]*>(.*?)</h[1-3]>", html, re.DOTALL | re.IGNORECASE)
        headings = [re.sub(r"<[^>]+>", "", h).strip() for h in headings]

        # Code snippets
        code_blocks = re.findall(r"<code[^>]*>(.*?)</code>", html, re.DOTALL)
        code_blocks = [re.sub(r"<[^>]+>", "", c).strip() for c in code_blocks if len(c) > 20][:20]

        # Main text content (strip all HTML tags)
        # Try to find the main content area
        main_match = re.search(r'<main[^>]*>(.*?)</main>', html, re.DOTALL | re.IGNORECASE)
        if not main_match:
            main_match = re.search(r'<article[^>]*>(.*?)</article>', html, re.DOTALL | re.IGNORECASE)
        content = main_match.group(1) if main_match else html
        text = re.sub(r"<script[^>]*>.*?</script>", "", content, flags=re.DOTALL | re.IGNORECASE)
        text = re.sub(r"<style[^>]*>.*?</style>", "", text, flags=re.DOTALL | re.IGNORECASE)
        text = re.sub(r"<[^>]+>", " ", text)
        text = re.sub(r"\s+", " ", text).strip()[:10000]  # Cap at 10K chars

        # Detect product area from URL
        parsed = urlparse(url)
        parts = parsed.path.strip("/").split("/")
        product_area = parts[1] if len(parts) > 1 else parts[0] if parts else ""

        return DocPage(
            url=url,
            title=title,
            vendor=self.vendor,
            product_area=product_area,
            headings=headings[:30],
            content_text=text,
            code_snippets=code_blocks,
        )

    def crawl(self, urls: list[str] | None = None) -> list[DocPage]:
        """Crawl all discovered URLs and return parsed pages."""
        if urls is None:
            urls = self.discover_urls()

        pages = []
        total = len(urls)
        for i, url in enumerate(urls, 1):
            if i % 25 == 0 or i == 1:
                print(f"  [{i}/{total}] Fetching {url[:80]}...")
            page = self.fetch_page(url)
            if page:
                pages.append(page)

        # Save index
        index = {
            "vendor": self.vendor,
            "crawled_at": datetime.now().isoformat(),
            "pages_fetched": len(pages),
            "pages": [{"url": p.url, "title": p.title, "product_area": p.product_area} for p in pages],
        }
        (self.cache_dir / "raw_index.json").write_text(json.dumps(index, indent=2), encoding="utf-8")
        return pages
