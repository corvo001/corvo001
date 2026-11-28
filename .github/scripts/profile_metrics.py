"""Render the aggregate metrics shown in the unified profile SVG."""

import re
from datetime import date
from html import escape


COMMIT_WINDOW_DAYS = 365
OTHER_COLOR = "#6e7681"


def render_stats(x: int, y: int, width: int, commits: int, periods: dict[str, int],
                 stars: int, snapshot: date) -> tuple[str, float]:
    center_x = width - 42
    center_y = 69
    shares = {name: total / commits if commits else 0.0 for name, total in periods.items()}
    rows = []
    for index, (label, value, emphasis) in enumerate((
        ("Total Stars Earned", f"{stars:,}", ""),
        (f"Commits (last {COMMIT_WINDOW_DAYS} days)", f"{commits:,}", " commit-total"),
        ("Repositories", "Public + private", ""),
        ("Snapshot", f"{snapshot:%d %b %Y}", ""),
    )):
        baseline = 54 + index * 26
        rows.append(
            f'  <g class="row" style="animation-delay:{460 + 80 * index}ms">\n'
            f'    <text class="metric-label" x="0" y="{baseline}">{label}</text>\n'
            f'    <text class="metric-value{emphasis}" x="{width - 104}" y="{baseline}" '
            f'text-anchor="end">{value}</text>\n'
            '  </g>'
        )
    rows_markup = "\n".join(rows)
    period_links = []
    # The default link comes last so a targeted sibling can hide it.
    for name, label, next_period in (
        ("week", "Week", "day"),
        ("day", "Day", "month"),
        ("month", snapshot.strftime("%b"), "week"),
    ):
        total = f"{periods[name]:,}"
        share = shares[name]
        arc = (
            f'\n      <circle class="period-arc" r="39" pathLength="100" '
            f'stroke-dasharray="{share * 100:.6f} 100" transform="rotate(-90)" aria-hidden="true"/>'
            if share else ""
        )
        period_links.append(f'''    <a class="commit-period" id="commits-{name}" href="#commits-{next_period}"
        aria-label="{total} commits for the {name} ({share:.1%} of the last {COMMIT_WINDOW_DAYS} days). Show the {next_period}.">{arc}
      <circle class="commit-hit" r="39" fill="transparent"/>
      <g class="row" style="animation-delay:650ms">
        <text class="month-value" y="2">{total}</text>
        <text class="month-label" y="21">{escape(label)}</text>
      </g>
    </a>''')
    period_markup = "\n".join(period_links)
    stats = f'''<g transform="translate({x} {y})">
  <text class="section-title" x="0" y="20">GITHUB STATS</text>
{rows_markup}
  <g transform="translate({center_x} {center_y})" text-anchor="middle">
    <circle class="month-track" r="39" aria-hidden="true"/>
{period_markup}
  </g>
</g>'''
    return stats, shares["month"]


def render_languages(x: int, y: int, width: int, languages) -> tuple[str, str]:
    ranked = sorted(
        (entry for entry in languages if entry["bytes"] > 0),
        key=lambda entry: (-entry["bytes"], entry["name"].casefold(), entry["name"]),
    )
    rows = ranked[:5]
    other_bytes = sum(entry["bytes"] for entry in ranked[5:])
    if other_bytes:
        rows.append({"name": "Other", "color": OTHER_COLOR, "bytes": other_bytes})

    total = sum(entry["bytes"] for entry in rows)
    offset = 0
    segments = []
    legend = []
    shares = []
    column_width = (width - 16) / 2
    name_limit = int((column_width - 70) / 8)
    for index, entry in enumerate(rows):
        size = entry["bytes"]
        name = entry["name"]
        label = name if len(name) <= name_limit else f"{name[:name_limit - 1]}…"
        color = entry.get("color") or OTHER_COLOR
        if not re.fullmatch(r"#[0-9A-Fa-f]{6}", color):
            color = OTHER_COLOR
        share = f"{size * 100 / total:.2f}%"
        if share == "0.00%":
            share = "<0.01%"
        shares.append(f"{name} {share}")

        left = width * offset / total
        offset += size
        right = width * offset / total
        segments.append(f'    <path d="M{left:.3f} 42H{right:.3f}V52H{left:.3f}Z" fill="{color}"/>')

        column = (index % 2) * (column_width + 16)
        baseline = 80 + (index // 2) * 26
        legend.append(
            f'  <g class="row" style="animation-delay:{600 + 70 * index}ms">\n'
            f'    <circle cx="{column + 4:g}" cy="{baseline - 5}" r="4" fill="{color}"/>\n'
            f'    <text class="language-label" x="{column + 15:g}" y="{baseline}">{escape(label)}</text>\n'
            f'    <text class="language-value" x="{column + column_width:g}" y="{baseline}" '
            f'text-anchor="end">{escape(share)}</text>\n'
            '  </g>'
        )

    summary = "Share of detected code bytes in owned public and private repositories, excluding forks."
    if not rows:
        return (f'''<g transform="translate({x} {y})">
  <text class="section-title" x="0" y="20">ACTIVITY LANGUAGES</text>
  <text class="meta" x="0" y="52">No language data</text>
</g>''', f"{summary} No language data.")

    segments_markup = "\n".join(segments)
    legend_markup = "\n".join(legend)
    return (f'''<g transform="translate({x} {y})">
  <text class="section-title" x="0" y="20">ACTIVITY LANGUAGES</text>
  <defs><clipPath id="profile-language-bar"><rect x="0" y="42" width="{width}" height="10" rx="5"/></clipPath></defs>
  <g clip-path="url(#profile-language-bar)">
    <g class="language-bar">
{segments_markup}
    </g>
  </g>
{legend_markup}
</g>''', f"{summary} {', '.join(shares)}.")
