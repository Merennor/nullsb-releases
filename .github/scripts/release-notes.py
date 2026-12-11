#!/usr/bin/env python3
"""Build release notes from the Null's Brawl download card on nulls.gg."""

from __future__ import annotations

import html
import re
import sys
from pathlib import Path

PAGE_URL = "https://nulls.gg/servers/nulls-brawl/"
MIRROR_URL = "https://dnull.xyz/latest_bs"


def read(path: str) -> str:
    file = Path(path)
    if not file.exists():
        return ""
    return file.read_text(encoding="utf-8", errors="replace")


def clean_html(fragment: str) -> str:
    fragment = re.sub(r"<br\s*/?>", "\n", fragment, flags=re.I)
    fragment = re.sub(r"</(?:p|div|li|h[1-6])>", "\n\n", fragment, flags=re.I)
    fragment = re.sub(r"<[^>]+>", "", fragment)
    fragment = html.unescape(fragment)
    fragment = re.sub(r"[ \t]+", " ", fragment)
    lines = [line.strip() for line in fragment.splitlines()]
    return re.sub(r"\n{3,}", "\n\n", "\n".join(lines)).strip()


def jina_content(text: str) -> str:
    if "Markdown Content:" not in text:
        return ""
    return text.split("Markdown Content:", 1)[1].strip()


def main() -> None:
    tag = sys.argv[1] if len(sys.argv) > 1 else ""
    page = read("page.html")

    version = ""
    changelog = ""
    size = ""

    # The download card contains: version badge, changelog paragraph and file size.
    match = re.search(r"Latest version:\s*v?([\d.]+)", page)
    if match:
        version = match.group(1)
    match = re.search(r'<p class="lead card-text">(.*?)</p>', page, re.S)
    if match:
        changelog = clean_html(match.group(1))
    match = re.search(r'badge-pill badge-warning">\s*(.*?)\s*</span>', page, re.S)
    if match:
        size = clean_html(match.group(1))

    # Cloudflare sometimes blocks the direct request. The workflow then saves
    # the same card fields through r.jina.ai into these files.
    if not version:
        match = re.search(r"v?([\d.]+)", jina_content(read("jina-header.txt")))
        if match:
            version = match.group(1)
    if not size:
        size = jina_content(read("jina-footer.txt")).strip()
    if not changelog:
        lines = []
        for line in jina_content(read("jina-body.txt")).splitlines():
            line = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", line).strip()
            if not line or line.startswith("#") or line.lower() == "download":
                continue
            lines.append(line)
        changelog = " ".join(lines).strip()

    # If the APK is already newer than the website, don't attach a stale changelog.
    if version and tag and version != tag:
        print(f"Page version v{version} does not match release tag {tag}; skipping changelog.")
        changelog = ""
        size = ""

    if changelog:
        meta = [
            part
            for part in (
                f"v{version}" if version else "",
                size,
                f"[nulls.gg]({PAGE_URL})",
            )
            if part
        ]
        notes = f"{changelog}\n\n---\n" + " · ".join(meta) + "\n"
    else:
        notes = f"Auto-mirrored from [{MIRROR_URL.removeprefix('https://')}]({MIRROR_URL})\n"

    Path("release-notes.md").write_text(notes, encoding="utf-8")
    print(f"Version: {version or 'unknown'}")
    print(f"Size: {size or 'unknown'}")
    print(f"Changelog: {changelog or 'unavailable'}")
    print("--- release notes ---")
    print(notes)


if __name__ == "__main__":
    main()
