"""Render GitHub Linguist aggregates without per-repository metadata."""

import re
from html import escape


def render_languages(languages, snapshot):
    ranked = sorted(
        (entry for entry in languages if entry["bytes"] > 0),
        key=lambda entry: (-entry["bytes"], entry["name"].casefold(), entry["name"]),
    )
    rows = ranked[:5]
    other_bytes = sum(entry["bytes"] for entry in ranked[5:])
    if other_bytes:
        rows.append({"name": "Other", "color": "#6e7681", "bytes": other_bytes})

    total = sum(entry["bytes"] for entry in rows)
    bar_segments = []
    legend_items = []
    shares = []
    cumulative_bytes = 0
    for index, entry in enumerate(rows):
        name = escape(entry["name"])
        color = entry.get("color") or ""
        if not re.fullmatch(r"#[0-9A-Fa-f]{6}", color):
            color = "#6e7681"

        byte_count = entry["bytes"]
        share = f"{byte_count * 100 / total:.2f}%"
        if share == "0.00%":
            share = "&lt;0.01%"
        shares.append(f"{name} {share}")

        left = 25 + 417 * cumulative_bytes / total
        cumulative_bytes += byte_count
        right = 25 + 417 * cumulative_bytes / total
        bar_segments.append(f'      <path d="M{left:.3f} 52H{right:.3f}V59H{left:.3f}Z" fill="{color}"/>')

        x = 25 + (index % 2) * 214
        y = 88 + (index // 2) * 24
        legend_items.append(
            f'    <g class="legend-item" style="animation-delay:{150 + index * 65}ms">\n'
            f'      <circle cx="{x + 4}" cy="{y - 4}" r="4" fill="{color}"/>\n'
            f'      <text x="{x + 14}" y="{y}">{name}</text>\n'
            f'      <text class="value" x="{x + 196}" y="{y}" text-anchor="end">{share}</text>\n'
            "    </g>"
        )

    description = "Share of detected code bytes across owned public and private repositories, excluding forks."
    if shares:
        description += " " + ", ".join(shares) + "."
    else:
        legend_items.append('    <text x="25" y="88">No language data</text>')
        description += " No language data."

    segments = "\n".join(bar_segments)
    legend = "\n".join(legend_items)
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="467" height="195" viewBox="0 0 467 195" role="img" aria-labelledby="title description">
  <title id="title">Repository languages</title>
  <desc id="description">{description} Authenticated snapshot from {snapshot}.</desc>
  <style>
    text {{ font: 14px 'Segoe UI', Ubuntu, sans-serif; fill: #c9d1d9; }}
    .header {{ fill: #58a6ff; font-size: 18px; font-weight: 600; }}
    .caption {{ fill: #a2acb9; font-size: 11px; }}
    .value {{ font-variant-numeric: tabular-nums; }}
    .bar {{ transform-box: fill-box; transform-origin: left center; animation: reveal 650ms ease-out both; }}
    .legend-item {{ animation: fade 300ms ease-out both; }}
    @keyframes reveal {{ from {{ transform: scaleX(0); }} to {{ transform: scaleX(1); }} }}
    @keyframes fade {{ from {{ opacity: 0; }} to {{ opacity: 1; }} }}
    @media (prefers-color-scheme: light) {{
      text {{ fill: #24292f; }}
      .header {{ fill: #0550ae; }}
      .caption {{ fill: #57606a; }}
    }}
    @media (prefers-reduced-motion: reduce) {{ .bar, .legend-item {{ animation: none; }} }}
  </style>
  <defs>
    <clipPath id="language-bar"><rect x="25" y="52" width="417" height="7" rx="3.5"/></clipPath>
  </defs>
  <text class="header" x="25" y="35">Repository Languages</text>
  <g clip-path="url(#language-bar)">
    <g class="bar">
{segments}
    </g>
  </g>
  <g>
{legend}
  </g>
  <text class="caption" x="25" y="163">Code bytes in owned public and private repositories · forks excluded</text>
  <text class="caption" x="25" y="180">Snapshot {snapshot:%d %b %Y}</text>
</svg>
'''
