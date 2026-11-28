"""Update README card URLs from the repository root.

Usage: python3 .github/scripts/version_cards.py assets/github-account.svg assets/top-languages.svg
"""

import argparse
import hashlib
import re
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
        if ElementTree.fromstring(data).tag != "{http://www.w3.org/2000/svg}svg":
            raise ValueError(f"Expected SVG data: {asset}")
        digest = hashlib.sha256(data).hexdigest()[:12]
        published = versions / f"{asset.stem}-{digest}.svg"

        initial = re.escape(f"./{asset.as_posix()}")
        versioned = re.escape(f"./{versions.as_posix()}/{asset.stem}-") + r"[0-9a-f]{12}\.svg"
        pattern = rf"<img\b[^>]*?\ssrc\s*=\s*(?P<quote>[\"'])(?P<path>{initial}|{versioned})(?P=quote)"
        matches = list(re.finditer(pattern, updated_readme))
        if len(matches) != 1:
            raise ValueError(f"Expected exactly one README image for {asset}")

        match = matches[0]
        previous = Path(match["path"])
        if previous.parent == versions and previous != published:
            retired.add(previous)
        start, end = match.span("path")
        updated_readme = updated_readme[:start] + f"./{published.as_posix()}" + updated_readme[end:]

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
