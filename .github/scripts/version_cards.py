"""Update README profile image URLs from the repository root.

Usage: python3 .github/scripts/version_cards.py assets/corvo-profile.svg assets/corvo-profile-mobile.svg
"""

import argparse
import hashlib
import json
import re
from html import escape
from pathlib import Path
from xml.etree import ElementTree


def version_cards(assets: list[Path]) -> None:
    readme = Path("README.md")
    previous_readme = readme.read_text(encoding="utf-8")
    updated_readme = previous_readme
    versions = Path("assets/versions")
    copies = {}
    retired = set()

    for asset in assets:
        if asset.parent != Path("assets") or asset.suffix != ".svg":
            raise ValueError(f"Expected an SVG directly under assets/: {asset}")

        data = asset.read_bytes()
        svg = ElementTree.fromstring(data)
        if svg.tag != "{http://www.w3.org/2000/svg}svg":
            raise ValueError(f"Expected SVG data: {asset}")
        if asset.name == "corvo-profile.svg" and "<!-- commit-periods:start -->" in updated_readme:
            period_data = svg.findtext("{http://www.w3.org/2000/svg}metadata[@id='commit-periods']", "{}")
            periods = json.loads(period_data)
            names = ("month", "week", "day")
            if not isinstance(periods, dict) or any(
                type(periods.get(name)) is not int or periods[name] < 0 for name in names
            ):
                raise ValueError("Expected nonnegative month, week, and day counts in the profile SVG.")
            counts = " | ".join(f"{periods[name]:,}" for name in names)
            table = (
                "\n\n  | This month | This week | Snapshot day |\n"
                "  | ---: | ---: | ---: |\n"
                f"  | {counts} |\n\n  "
            )
            updated_readme, blocks = re.subn(
                r"(<!-- commit-periods:start -->).*?(<!-- commit-periods:end -->)",
                lambda match: match[1] + table + match[2], updated_readme, flags=re.S,
            )
            if blocks != 1:
                raise ValueError("Expected exactly one commit activity table in README.md.")
        digest = hashlib.sha256(data).hexdigest()[:12]
        published = versions / f"{asset.stem}-{digest}.svg"

        initial = re.escape(f"./{asset.as_posix()}")
        versioned = re.escape(f"./{versions.as_posix()}/{asset.stem}-") + r"[0-9a-f]{12}\.svg"
        pattern = (
            rf"(?:<img\b[^>]*?\ssrc|<source\b[^>]*?\ssrcset)\s*=\s*"
            rf"(?P<quote>[\"'])(?P<path>{initial}|{versioned})(?P=quote)[^>]*>"
        )
        matches = list(re.finditer(pattern, updated_readme))
        if len(matches) != 1:
            raise ValueError(f"Expected exactly one README image for {asset}")

        match = matches[0]
        previous = Path(match["path"])
        if previous.parent == versions and previous != published:
            retired.add(previous)
        start, end = match.span("path")
        tag = updated_readme[match.start():start] + f"./{published.as_posix()}" + updated_readme[end:match.end()]
        description = svg.findtext("{http://www.w3.org/2000/svg}desc")
        if tag.startswith("<img") and description:
            alt = escape(description, quote=True)
            tag = re.sub(r"\salt=([\"']).*?\1", lambda _: f' alt="{alt}"', tag, count=1)
        updated_readme = updated_readme[:match.start()] + tag + updated_readme[match.end():]

        if not published.exists():
            copies[published] = data
        elif published.read_bytes() != data:
            raise ValueError(f"Existing version does not match {asset}: {published}")

    if copies:
        versions.mkdir(exist_ok=True)
        for published, data in copies.items():
            published.write_bytes(data)
    if updated_readme != previous_readme:
        readme.write_text(updated_readme, encoding="utf-8")
    for previous in retired:
        previous.unlink(missing_ok=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("assets", nargs="+", type=Path)
    args = parser.parse_args()
    if len(set(args.assets)) != len(args.assets):
        parser.error("Each SVG path must be supplied once.")
    try:
        version_cards(args.assets)
    except (OSError, ValueError, ElementTree.ParseError) as error:
        raise SystemExit(str(error)) from error
