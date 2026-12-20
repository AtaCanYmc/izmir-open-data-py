import importlib.util
import shutil
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
BUILD_SITE_PATH = ROOT / "scripts" / "build_site.py"


def _load_build_site():
    spec = importlib.util.spec_from_file_location("build_site", BUILD_SITE_PATH)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def test_concepts_pages_registered_and_mapped():
    build_site = _load_build_site()
    concept_outputs = [page.output for page in build_site.CONCEPTS]

    assert "concepts/index.html" in concept_outputs
    assert "concepts/01-architecture-and-lifecycle.html" in concept_outputs
    assert "concepts/02-network-security-and-ssrf.html" in concept_outputs
    assert "concepts/03-input-and-output-safety.html" in concept_outputs
    assert "concepts/04-resilience-and-streaming.html" in concept_outputs
    assert "concepts/05-schemas-and-validation.html" in concept_outputs
    assert "concepts/06-geospatial-and-columnar.html" in concept_outputs
    assert "concepts/07-mcp-architecture.html" in concept_outputs
    assert "concepts/08-testing-and-contracts.html" in concept_outputs
    for page in build_site.CONCEPTS:
        assert page in build_site.PAGES


def test_build_site_renders_concepts_with_zero_broken_links(tmp_path, monkeypatch):
    build_site = _load_build_site()
    temp_site = tmp_path / "site"
    temp_site.mkdir()

    # Copy static site assets so find_broken_links() checks the full site cleanly.
    for static_name in ("index.html", "styles.css", "app.js"):
        shutil.copy2(ROOT / "site" / static_name, temp_site / static_name)
    shutil.copytree(ROOT / "site" / "assets", temp_site / "assets")

    monkeypatch.setattr(build_site, "SITE", temp_site)
    build_site.main()

    for page in build_site.PAGES:
        assert (temp_site / page.output).is_file(), f"Missing rendered {page.output}"

    concepts_index = (temp_site / "concepts" / "index.html").read_text(encoding="utf-8")
    assert "Engineering concepts" in concepts_index
    assert "01-architecture-and-lifecycle.html" in concepts_index
    assert "02-network-security-and-ssrf.html" in concepts_index
    assert "03-input-and-output-safety.html" in concepts_index
    assert "04-resilience-and-streaming.html" in concepts_index
    assert "05-schemas-and-validation.html" in concepts_index
    assert "06-geospatial-and-columnar.html" in concepts_index
    assert "07-mcp-architecture.html" in concepts_index
    assert "08-testing-and-contracts.html" in concepts_index

    ssrf_html = (
        temp_site / "concepts" / "02-network-security-and-ssrf.html"
    ).read_text(encoding="utf-8")
    assert (
        "https://github.com/AtaCanYmc/izmir-open-data-py/blob/main/src/izmir_open_data/core/security.py"
        in ssrf_html
    )

    sitemap = (temp_site / "sitemap.xml").read_text(encoding="utf-8")
    assert "concepts/index.html" in sitemap
    assert "concepts/02-network-security-and-ssrf.html" in sitemap
    assert "concepts/04-resilience-and-streaming.html" in sitemap
    assert "concepts/05-schemas-and-validation.html" in sitemap
    assert "concepts/06-geospatial-and-columnar.html" in sitemap
    assert "concepts/07-mcp-architecture.html" in sitemap
    assert "concepts/08-testing-and-contracts.html" in sitemap
    assert build_site.find_broken_links() == []


def test_rewrite_link_rejects_broken_relative_target():
    build_site = _load_build_site()
    concept_page = build_site.CONCEPTS[0]

    with pytest.raises(SystemExit, match="broken link"):
        build_site.rewrite_link("nonexistent-concept-page.md", concept_page)


def test_find_broken_links_detects_missing_page_and_missing_fragment(
    tmp_path, monkeypatch
):
    build_site = _load_build_site()
    temp_site = tmp_path / "site"
    temp_site.mkdir()

    for static_name in ("index.html", "styles.css", "app.js"):
        shutil.copy2(ROOT / "site" / static_name, temp_site / static_name)
    shutil.copytree(ROOT / "site" / "assets", temp_site / "assets")

    monkeypatch.setattr(build_site, "SITE", temp_site)
    build_site.main()

    target = temp_site / "concepts" / "index.html"
    original = target.read_text(encoding="utf-8")
    target.write_text(
        original
        + '<a href="missing-page.html">bad</a>'
        + '<a href="01-architecture-and-lifecycle.html#nonexistent-anchor">bad2</a>',
        encoding="utf-8",
    )

    broken = build_site.find_broken_links()
    assert any("missing-page.html" in item for item in broken)
    assert any("nonexistent-anchor" in item for item in broken)


def test_html_escaping_and_language_metadata(tmp_path, monkeypatch):
    build_site = _load_build_site()
    temp_site = tmp_path / "site"
    temp_site.mkdir()

    for static_name in ("index.html", "styles.css", "app.js"):
        shutil.copy2(ROOT / "site" / static_name, temp_site / static_name)
    shutil.copytree(ROOT / "site" / "assets", temp_site / "assets")

    monkeypatch.setattr(build_site, "SITE", temp_site)
    build_site.main()

    arch_html = (
        temp_site / "concepts" / "01-architecture-and-lifecycle.html"
    ).read_text(encoding="utf-8")
    assert '<html lang="en">' in arch_html
    assert '<meta property="og:locale" content="en_US">' in arch_html
    assert (
        "<title>Architecture &amp; lifecycle | izmir-open-data-py</title>" in arch_html
    )
    assert (
        '<meta property="og:title" content="Architecture &amp; lifecycle">' in arch_html
    )
    assert ">Architecture &amp; lifecycle</a>" in arch_html
    assert "Architecture & lifecycle" not in arch_html

    client_html = (temp_site / "CLIENT.html").read_text(encoding="utf-8")
    assert '<html lang="tr">' in client_html
    assert '<meta property="og:locale" content="tr_TR">' in client_html
    assert "<title>Python istemcisi | izmir-open-data-py</title>" in client_html
    assert "Architecture &amp; lifecycle" in client_html
    assert "Architecture & lifecycle" not in client_html

    geo_html = (temp_site / "concepts" / "06-geospatial-and-columnar.html").read_text(
        encoding="utf-8"
    )
    assert '<html lang="en">' in geo_html
    assert '<meta property="og:locale" content="en_US">' in geo_html
    assert "<title>Geospatial &amp; columnar | izmir-open-data-py</title>" in geo_html
    assert "Geospatial & columnar" not in geo_html

    testing_html = (temp_site / "concepts" / "08-testing-and-contracts.html").read_text(
        encoding="utf-8"
    )
    assert '<html lang="en">' in testing_html
    assert '<meta property="og:locale" content="en_US">' in testing_html
    assert "<title>Testing &amp; contracts | izmir-open-data-py</title>" in testing_html
    assert "Testing & contracts" not in testing_html

    cbs_html = (temp_site / "specs" / "CBS.html").read_text(encoding="utf-8")
    assert '<html lang="tr">' in cbs_html
    assert '<meta property="og:locale" content="tr_TR">' in cbs_html


def test_rewrite_link_preserves_fragments_external_urls_and_anchors():
    build_site = _load_build_site()
    concepts_index = build_site.CONCEPTS[0]

    assert (
        build_site.rewrite_link("../CLIENT.md#önbellek", concepts_index)
        == "../CLIENT.html#önbellek"
    )
    assert (
        build_site.rewrite_link(
            "01-architecture-and-lifecycle.md#1-what-is-it", concepts_index
        )
        == "01-architecture-and-lifecycle.html#1-what-is-it"
    )
    assert (
        build_site.rewrite_link("https://example.com/docs", concepts_index)
        == "https://example.com/docs"
    )
    assert build_site.rewrite_link("#section", concepts_index) == "#section"


def test_render_nav_relative_paths_and_active_marker():
    build_site = _load_build_site()
    concepts_index = build_site.CONCEPTS[0]
    client_page = build_site.GUIDES[0]

    concept_nav = build_site.render_nav(concepts_index)
    assert '<li><a href="../CLIENT.html">Python istemcisi</a></li>' in concept_nav
    assert '<li><a href="../specs/index.html">Genel bakış</a></li>' in concept_nav
    assert (
        '<li><a href="index.html" aria-current="page">Overview</a></li>' in concept_nav
    )
    assert concept_nav.count('aria-current="page"') == 1

    root_nav = build_site.render_nav(client_page)
    assert (
        '<li><a href="CLIENT.html" aria-current="page">Python istemcisi</a></li>'
        in root_nav
    )
    assert '<li><a href="concepts/index.html">Overview</a></li>' in root_nav
    assert (
        '<li><a href="concepts/02-network-security-and-ssrf.html">Network security &amp; SSRF</a></li>'
        in root_nav
    )
    assert root_nav.count('aria-current="page"') == 1
