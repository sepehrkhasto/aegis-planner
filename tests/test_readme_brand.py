# SPDX-License-Identifier: GPL-3.0-or-later
"""The GitHub page: every local image the READMEs show exists, and the generated artwork is safe, valid SVG."""
import re
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DOCS = ("README.md", "README.fa.md", "SECURITY.md", "CONTRIBUTING.md", "CHANGELOG.md")


def _local_images(text: str) -> set[str]:
    refs = set(re.findall(r'(?:src|srcset)="([^"]+)"', text)) | set(re.findall(r"!\[[^\]]*\]\(([^)]+)\)", text))
    return {r for r in refs if not r.startswith(("http://", "https://"))}


def test_every_image_on_the_github_page_exists():
    for name in DOCS:
        for ref in _local_images((ROOT / name).read_text(encoding="utf-8")):
            assert (ROOT / ref).is_file(), f"{name} shows a missing image: {ref}"


def test_brand_svgs_are_valid_and_self_contained():
    svgs = sorted((ROOT / "docs" / "brand").glob("*.svg"))
    assert len(svgs) >= 10
    for p in svgs:
        src = p.read_text(encoding="utf-8")
        ET.fromstring(src)                                                  # well-formed XML
        low = src.lower()
        assert "<script" not in low and "onload" not in low and "<foreignobject" not in low, p.name
        assert not re.search(r'href="(?!#)', src), f"{p.name} refers to something outside itself"
        assert "<text" not in low, f"{p.name}: words must be paths (no web font on GitHub)"


def test_readmes_tell_the_current_story():
    from aegis_desktop import __version__
    for name in ("README.md", "README.fa.md"):
        t = (ROOT / name).read_text(encoding="utf-8")
        assert "Argon2id" in t and f"v{__version__}" in t and f"Setup-{__version__}.exe" in t
        assert re.search(r"hero(-fa)?-dark\.svg", t) and re.search(r"hero(-fa)?-light\.svg", t) and "prefers-color-scheme" in t
    fa = (ROOT / "README.fa.md").read_text(encoding="utf-8")
    assert "hero-fa-dark.svg" in fa and "table-glance-fa-dark.webp" in fa   # the Persian page has its own artwork


def test_readmes_offer_older_versions_and_warn_about_the_one_way_upgrade():
    for name in ("README.md", "README.fa.md"):
        t = (ROOT / name).read_text(encoding="utf-8")
        assert "releases/tag/v2.11.10" in t and "/releases)" in t and "[!IMPORTANT]" in t
    notes = (ROOT / "docs" / "release-notes" / "3.2.0.md").read_text(encoding="utf-8")
    assert "v2.11.10" in notes and "Argon2id" in notes and "[!IMPORTANT]" in notes
    wf = (ROOT / ".github" / "workflows" / "release.yml").read_text(encoding="utf-8")
    assert "docs/release-notes/$v.md" in wf


def test_alerts_sit_outside_html_blocks():
    """GitHub only draws a «> [!IMPORTANT]» box at the top level: inside <div dir="rtl"> it shows the raw marker."""
    for name in ("README.md", "README.fa.md", "docs/release-notes/3.2.0.md"):
        depth = 0
        for line in (ROOT / name).read_text(encoding="utf-8").splitlines():
            depth += line.count("<div") - line.count("</div>")
            if line.startswith("> [!"):
                assert depth == 0, f"{name}: an alert inside a <div>"
