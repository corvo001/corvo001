import re
import sys
from pathlib import Path
from xml.etree import ElementTree


def replace_once(svg, pattern, replacement):
    updated, matches = re.subn(pattern, replacement, svg)
    if matches != 1:
        raise SystemExit(f"Unexpected stats SVG: expected one match for {pattern}")
    return updated


calendar = sys.stdin.read()
headings = re.findall(
    r'<h2\b[^>]*\bid="js-contribution-activity-description"[^>]*>(.*?)</h2>',
    calendar,
    re.DOTALL,
)
match = re.fullmatch(
    r"\s*(\d+|\d{1,3}(?:,\d{3})+)\s+contributions?\s+in\s+the\s+last\s+year\s*",
    headings[0] if len(headings) == 1 else "",
)
if match is None:
    raise SystemExit("Could not verify the total in GitHub's public contribution calendar")

total = f"{int(match[1].replace(',', '')):,}"
path = Path(sys.argv[1])
svg = path.read_text(encoding="utf-8")
svg = replace_once(
    svg,
    r">Total Commits \(last year\):</text>",
    ">Contributions (last year):</text>",
)
svg = replace_once(
    svg,
    r'data-testid="commits"(\s*>\s*)[\d,]+(\s*</text>)',
    lambda value: f'data-testid="annual-contributions"{value[1]}{total}{value[2]}',
)
svg = replace_once(
    svg,
    r"Total Commits\s*\(last year\)\s*:\s*\d+(?:,\d{3})*",
    f"Contributions (last year), including anonymized private activity: {total}",
)
ElementTree.fromstring(svg)
path.write_text(svg, encoding="utf-8")
