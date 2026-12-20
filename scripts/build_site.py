#!/usr/bin/env python3
"""Render docs/*.md into the GitHub Pages site and check its internal links.

The landing page (site/index.html) is written by hand. Every other page comes
from Markdown, so the site cannot drift from the docs. Run it with:

    uv run python scripts/build_site.py
"""

from __future__ import annotations

import html
import os
import re
import sys
import tomllib
from dataclasses import dataclass
from html.parser import HTMLParser
from pathlib import Path, PurePosixPath
from string import Template
from urllib.parse import quote, unquote, urlsplit

from markdown_it import MarkdownIt
from markdown_it.token import Token
from pygments import highlight
from pygments.formatters import HtmlFormatter
from pygments.lexers import get_lexer_by_name
from pygments.util import ClassNotFound

ROOT = Path(__file__).resolve().parent.parent
DOCS = ROOT / "docs"
SITE = ROOT / "site"
TEMPLATE = Template(
    (ROOT / "scripts" / "site_template.html").read_text(encoding="utf-8")
)
BASE_URL = "https://atacanymc.com.tr/izmir-open-data-py/"
REPO_URL = "https://github.com/AtaCanYmc/izmir-open-data-py/blob/main/"


@dataclass(frozen=True)
class Page:
    source: str
    title: str
    description: str
    lang: str = "tr"

    @property
    def output(self) -> str:
        path = PurePosixPath(self.source)
        name = "index" if path.name == "README.md" else path.stem
        return str(path.with_name(f"{name}.html"))

    @property
    def og_locale(self) -> str:
        return "en_US" if self.lang == "en" else "tr_TR"


GUIDES = [
    Page(
        "CLIENT.md",
        "Python istemcisi",
        "IzmirClient ile İzmir açık verisini sorgulama: önbellek, yeniden deneme, CKAN sorguları, DataFrame, Parquet ve GeoJSON.",
    ),
    Page(
        "CLI.md",
        "Terminal aracı",
        "izmir-data komutları: veri seti arama, datastore sorgulama, özet istatistik ve servis sağlığı.",
    ),
    Page(
        "MCP.md",
        "MCP sunucusu",
        "izmir-mcp sunucusunu Claude Desktop, Claude Code ve Cursor ile kullanma; araçlar ve sınırlar.",
    ),
    Page(
        "ENDPOINTS.md",
        "Uç nokta kataloğu",
        "ESHOT, İZSU, İZBAN, metro, eczane ve CKAN dahil bütün izmir-open-data-py modülleri ve metotları.",
    ),
    Page(
        "EXAMPLES.md",
        "Örnekler",
        "izmir-open-data-py için çalıştırılabilir örnek betikler.",
    ),
]
SPECS = [
    Page(
        "specs/README.md",
        "Genel bakış",
        "İzmir Büyükşehir Belediyesi web servis şartnamelerinin dizini ve ortak kurallar.",
    ),
    Page(
        "specs/CBS.md", "CBS", "CBS katmanları ve yakındaki duraklar servis şartnamesi."
    ),
    Page(
        "specs/IZBAN.md",
        "İZBAN",
        "İZBAN istasyon, sefer ve tarife servis şartnamesi.",
    ),
    Page(
        "specs/IZSU.md", "İZSU", "İZSU baraj, su üretimi ve kesinti servis şartnamesi."
    ),
    Page(
        "specs/METRO_TRAMVAY.md",
        "Metro ve tramvay",
        "İzmir Metro ve tramvay servis şartnamesi.",
    ),
    Page(
        "specs/YAZILIM_SUBE.md",
        "Yazılım Şube",
        "Eczane, kültür sanat, hal fiyatları ve hava kalitesi servis şartnamesi.",
    ),
]
CONCEPTS = [
    Page(
        "concepts/README.md",
        "Overview",
        "Engineering concepts and architecture overview for izmir-open-data-py.",
        lang="en",
    ),
    Page(
        "concepts/01-architecture-and-lifecycle.md",
        "Architecture & lifecycle",
        "Async HTTP client layering, httpx/httpcore connection pooling, and namespace composition.",
        lang="en",
    ),
    Page(
        "concepts/02-network-security-and-ssrf.md",
        "Network security & SSRF",
        "SSRF allowlists, non-global IP blocking, DNS rebinding, IP pinning, redirects, and auth isolation.",
        lang="en",
    ),
    Page(
        "concepts/03-input-and-output-safety.md",
        "Input & output safety",
        "Path traversal protection, iterative URL decoding, segment validation, and CSV formula safety.",
        lang="en",
    ),
    Page(
        "concepts/04-resilience-and-streaming.md",
        "Resilience & streaming",
        "Timeouts, typed errors, retry with backoff and Retry-After, TTL caching, pagination, and async streaming.",
        lang="en",
    ),
    Page(
        "concepts/05-schemas-and-validation.md",
        "Schemas & validation",
        "Pydantic v2 TypeAdapter, aliases and serialization, defensive coercion, date normalization, and RFC-4180 CSV.",
        lang="en",
    ),
    Page(
        "concepts/06-geospatial-and-columnar.md",
        "Geospatial & columnar",
        "Coordinate normalization, WGS84 axis order, RFC 7946 GeoJSON, WKB points, Apache Parquet, and GeoParquet v1.1.0.",
        lang="en",
    ),
    Page(
        "concepts/07-mcp-architecture.md",
        "MCP architecture",
        "Model Context Protocol over stdio, tool taxonomy, safe serialization, 64 KB response limits, and bounded concurrency.",
        lang="en",
    ),
    Page(
        "concepts/08-testing-and-contracts.md",
        "Testing & contracts",
        "Cross-SDK contract testing, offline testing with respx and MockIzmirClient, mypy type safety, and compatibility.",
        lang="en",
    ),
]
PAGES = GUIDES + SPECS + CONCEPTS


def slugify(text: str) -> str:
    """Match the heading anchors GitHub generates, so links work in both places."""
    return re.sub(r"[^\w\- ]", "", text.strip().lower()).replace(" ", "-")


def heading_id(text: str) -> str:
    """Use the module name as the anchor for `client.<module>` catalogue headings."""
    module = re.search(r"\(client\.(\w+)\)$", text)
    return module[1] if module else slugify(text)


def highlight_code(code: str, language: str, _attrs: str) -> str:
    try:
        lexer = get_lexer_by_name(language or "text")
    except ClassNotFound:
        lexer = get_lexer_by_name("text")
    return str(highlight(code, lexer, HtmlFormatter(nowrap=True)))


def rewrite_link(href: str, page: Page) -> str:
    """Point links at rendered pages, or at GitHub for files outside the site."""
    parts = urlsplit(href)
    if parts.scheme or not parts.path:
        return href
    target = (DOCS / page.source).parent / unquote(parts.path)
    if not target.exists():
        raise SystemExit(f"docs/{page.source}: broken link {href}")
    relative = Path(os.path.normpath(target)).relative_to(ROOT).as_posix()
    fragment = f"#{parts.fragment}" if parts.fragment else ""
    for other in PAGES:
        if relative == f"docs/{other.source}":
            base = PurePosixPath(page.output).parent
            return os.path.relpath(other.output, base) + fragment
    return REPO_URL + quote(relative) + fragment


def plain_text(token: Token) -> str:
    return "".join(
        child.content
        for child in token.children or []
        if child.type in ("text", "code_inline")
    )


def render_markdown(page: Page) -> tuple[str, list[tuple[str, str]]]:
    md = MarkdownIt("commonmark", {"highlight": highlight_code}).enable("table")
    tokens = md.parse((DOCS / page.source).read_text(encoding="utf-8"))
    toc: list[tuple[str, str]] = []
    for index, token in enumerate(tokens):
        if token.type == "heading_open":
            text = plain_text(tokens[index + 1])
            anchor = heading_id(text)
            token.attrSet("id", anchor)
            if token.tag == "h2":
                toc.append((anchor, re.sub(r" \(client\.\w+\)$", "", text)))
        for child in token.children or []:
            if child.type == "link_open":
                child.attrSet("href", rewrite_link(str(child.attrGet("href")), page))
    body = md.renderer.render(tokens, md.options, {})
    body = body.replace("<table>", '<div class="table-scroll"><table>')
    return body.replace("</table>", "</table></div>"), toc


def render_nav(current: Page) -> str:
    base = PurePosixPath(current.output).parent
    lines = []
    for label, pages in (
        ("Kılavuzlar", GUIDES),
        ("Servis şartnameleri", SPECS),
        ("Engineering concepts", CONCEPTS),
    ):
        lines.append(f"<p>{label}</p><ul>")
        for page in pages:
            active = ' aria-current="page"' if page == current else ""
            href = os.path.relpath(page.output, base)
            lines.append(
                f'<li><a href="{href}"{active}>{html.escape(page.title)}</a></li>'
            )
        lines.append("</ul>")
    return "\n".join(lines)


def render_toc(entries: list[tuple[str, str]]) -> str:
    if len(entries) < 2:
        return ""
    items = "\n".join(
        f'<li><a href="#{anchor}">{html.escape(text)}</a></li>'
        for anchor, text in entries
    )
    return f"<p>Bu sayfada</p><ul>\n{items}\n</ul>"


def build_page(page: Page, version: str) -> None:
    content, toc = render_markdown(page)
    output = SITE / page.output
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(
        TEMPLATE.substitute(
            lang=page.lang,
            og_locale=page.og_locale,
            title=html.escape(page.title, quote=True),
            description=html.escape(page.description, quote=True),
            canonical=BASE_URL + page.output,
            base_url=BASE_URL,
            root="../" * page.output.count("/"),
            version=version,
            nav=render_nav(page),
            toc=render_toc(toc),
            content=content,
            edit_url=f"{REPO_URL}docs/{page.source}",
        ),
        encoding="utf-8",
    )


def build_sitemap() -> None:
    urls = [BASE_URL, *(BASE_URL + page.output for page in PAGES)]
    entries = "\n".join(f"  <url><loc>{url}</loc></url>" for url in urls)
    (SITE / "sitemap.xml").write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        f"{entries}\n</urlset>\n",
        encoding="utf-8",
    )


class LinkCollector(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.ids: set[str] = set()
        self.links: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        for name, value in attrs:
            if name == "id" and value:
                self.ids.add(value)
            elif name in ("href", "src") and value:
                self.links.append(value)


def find_broken_links() -> list[str]:
    pages: dict[Path, LinkCollector] = {}
    for path in [SITE / "index.html", *(SITE / page.output for page in PAGES)]:
        pages[path] = LinkCollector()
        pages[path].feed(path.read_text(encoding="utf-8"))

    broken = []
    for path, page in pages.items():
        for link in page.links:
            parts = urlsplit(link)
            if parts.scheme or parts.netloc:
                continue
            target = path
            if parts.path:
                target = Path(os.path.normpath(path.parent / unquote(parts.path)))
            fragment = unquote(parts.fragment)
            if not target.is_file() or (
                fragment and target in pages and fragment not in pages[target].ids
            ):
                broken.append(f"{path.relative_to(SITE)}: {link}")
    return broken


def main() -> None:
    project = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    for page in PAGES:
        build_page(page, project["project"]["version"])
    build_sitemap()

    broken = find_broken_links()
    if broken:
        sys.exit("Broken links:\n" + "\n".join(broken))
    print(f"Built {len(PAGES)} pages into {SITE}")


if __name__ == "__main__":
    main()
