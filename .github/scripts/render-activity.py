"""Build the profile card from GitHub's publicly visible contribution calendar."""

import re
import sys
from datetime import date, timedelta
from html.parser import HTMLParser
from pathlib import Path
from xml.etree import ElementTree


class Calendar(HTMLParser):
    def __init__(self):
        super().__init__()
        self.days = {}
        self.tooltips = {}
        self.headings = []
        self.capture = None
        self.text = []

    def handle_starttag(self, tag, attributes):
        attrs = dict(attributes)
        if tag == "td" and "ContributionCalendar-day" in attrs.get("class", "").split():
            if "data-date" in attrs:
                key = attrs["id"]
                if key in self.days:
                    raise ValueError("Duplicate day cell")
                self.days[key] = date.fromisoformat(attrs["data-date"])
        elif tag == "h2" and attrs.get("id") == "js-contribution-activity-description":
            self.capture = (tag, None)
            self.text = []
        elif tag == "tool-tip" and attrs.get("for", "").startswith("contribution-day-component-"):
            self.capture = (tag, attrs["for"])
            self.text = []

    def handle_data(self, data):
        if self.capture is not None:
            self.text.append(data)

    def handle_endtag(self, tag):
        if self.capture is None or self.capture[0] != tag:
            return
        _, key = self.capture
        value = " ".join("".join(self.text).split())
        if key is None:
            self.headings.append(value)
        else:
            if key in self.tooltips:
                raise ValueError("Duplicate daily count")
            self.tooltips[key] = value
        self.capture = None
        self.text = []


COUNT = r"(No|[0-9]+|[0-9]{1,3}(?:,[0-9]{3})+)"


def parse_count(pattern, label):
    match = re.fullmatch(pattern, label)
    if match is None:
        raise ValueError("Unrecognized calendar count")
    count = match[1].replace(",", "")
    return 0 if count == "No" else int(count)


def read_calendar(html):
    calendar = Calendar()
    calendar.feed(html)
    calendar.close()
    if len(calendar.headings) != 1 or calendar.days.keys() != calendar.tooltips.keys():
        raise ValueError("Missing annual count or daily entries")
    annual = parse_count(rf"{COUNT} contributions? in the last year", calendar.headings[0])
    daily = {
        day: parse_count(rf"{COUNT} contributions? on .+", calendar.tooltips[key])
        for key, day in calendar.days.items()
    }
    if len(daily) != len(calendar.days) or len(daily) < 90:
        raise ValueError("Missing or duplicate calendar dates")
    end = max(daily)
    if len(daily) != (end - min(daily)).days + 1 or sum(daily.values()) != annual:
        raise ValueError("Daily counts do not reconcile with GitHub's annual total")

    recent = tuple(daily[end - timedelta(days=offset)] for offset in range(90))
    totals = (sum(recent[:7]), sum(recent[:30]), sum(recent), annual)
    active_days = sum(value > 0 for value in recent[:30])
    return totals, active_days, end


def render_activity(totals, active_days, end):
    labels = ("Last 7 days", "Last 30 days", "Last 90 days", "Last year")
    descriptions = ", ".join(f"{label}: {value:,}" for label, value in zip(labels, totals))
    rows = []
    for index, (label, value) in enumerate(zip(labels, totals)):
        y = 69 + index * 24
        rows.append(
            f'  <g class="row" style="animation-delay:{130 + index * 100}ms">\n'
            f'    <text x="25" y="{y}">{label}</text>\n'
            f'    <text x="247" y="{y}" class="value" text-anchor="end">{value:,}</text>\n'
            '  </g>'
        )
    row_markup = "\n".join(rows)
    coverage = f"{active_days * 100 / 30:.3f}"
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="467" height="195" viewBox="0 0 467 195" role="img" aria-labelledby="title description">
  <title id="title">GitHub activity</title>
  <desc id="description">Contributions recorded by GitHub through {end}. {descriptions}. Active on {active_days} of the last 30 days.</desc>
  <style>
    text {{ font: 14px 'Segoe UI', Ubuntu, sans-serif; fill: #c9d1d9; }}
    .header {{ fill: #58a6ff; font-size: 18px; font-weight: 600; }}
    .value {{ font-weight: 600; font-variant-numeric: tabular-nums; }}
    .share {{ font-size: 24px; font-weight: 700; }}
    .caption {{ font-size: 11px; fill: #a2acb9; }}
    .track, .progress {{ stroke: #58a6ff; }}
    .row {{ animation: appear 300ms ease-out both; }}
    .progress {{ animation: draw 900ms ease-out both; }}
    @keyframes appear {{ from {{ opacity: 0; }} to {{ opacity: 1; }} }}
    @keyframes draw {{ from {{ stroke-dasharray: 0 100; }} }}
    @media (prefers-color-scheme: light) {{
      text {{ fill: #1f2328; }}
      .header {{ fill: #0969da; }}
      .caption {{ fill: #53606e; }}
      .track, .progress {{ stroke: #0969da; }}
    }}
    @media (prefers-reduced-motion: reduce) {{ .row, .progress {{ animation: none; }} }}
  </style>
  <text class="header" x="25" y="35">GitHub Activity</text>
{row_markup}
  <circle class="track" cx="375" cy="103" r="40" fill="none" stroke-opacity=".20" stroke-width="5"/>
  <circle class="progress" cx="375" cy="103" r="40" fill="none"
    stroke-width="5" stroke-linecap="round" pathLength="100" stroke-dasharray="{coverage} 100"
    transform="rotate(-90 375 103)" opacity="{int(active_days > 0)}"/>
  <text class="share" x="375" y="105" text-anchor="middle">{active_days}/30</text>
  <text class="caption" x="375" y="122" text-anchor="middle">active days</text>
  <text class="caption" x="25" y="172">Calendar through {end:%d %b %Y} UTC</text>
</svg>
"""


def main():
    try:
        svg = render_activity(*read_calendar(sys.stdin.read()))
        ElementTree.fromstring(svg)
    except (KeyError, ValueError, ElementTree.ParseError) as exc:
        raise SystemExit(f"GitHub calendar could not be verified: {exc}") from exc
    Path(sys.argv[1]).write_text(svg, encoding="utf-8")


if __name__ == "__main__":
    main()
