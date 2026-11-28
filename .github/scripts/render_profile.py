"""Render the CORVO profile and its live aggregate statistics as one SVG."""

from html import escape

from profile_eye import render_eye
from profile_metrics import COMMIT_WINDOW_DAYS, render_languages, render_stats


def render_profile(commits, monthly_commits, stars, snapshot, languages, mobile=False):
    if mobile:
        width, height = 460, 685
        eye = render_eye(198, 30, 64, 124)
        identity_x, prompt_y = 230, 172
        headline_y, skills_y = 211, 239
        anchor = ' text-anchor="middle"'
        stats_x, stats_y, stats_width = 41, 290, 378
        languages_x, languages_y, languages_width = 41, 469, 378
        separator = "M41 265H419 M41 451H419 M41 630H419"
        footer_y = 657
    else:
        width, height = 900, 462
        eye = render_eye(112, 34, 75, 146)
        identity_x, prompt_y = 255, 71
        headline_y, skills_y = 118, 152
        anchor = ""
        stats_x, stats_y, stats_width = 49, 235, 375
        languages_x, languages_y, languages_width = 491, 235, 360
        separator = "M49 207H851 M455 239V379 M49 401H851 M219 54V163"
        footer_y = 431

    stats = render_stats(stats_x, stats_y, stats_width, commits, monthly_commits, stars, snapshot)
    legend, shares = render_languages(languages_x, languages_y, languages_width, languages)
    cursor = '' if mobile else '\n    <rect class="profile-cursor" x="359" y="60" width="7" height="12" rx="1"/>'
    description = escape(
        "Daniel Cuervo, Software Developer · CORVO. "
        f"{stars:,} stars earned. {commits:,} indexed commits in the last {COMMIT_WINDOW_DAYS} days. "
        f"{monthly_commits:,} commits in {snapshot:%B %Y}. {shares} "
        f"Updated {snapshot:%d %b %Y}. Designed & Developed by CORVO."
    )
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img" aria-labelledby="profile-title profile-description">
  <title id="profile-title">Daniel Cuervo · CORVO</title>
  <desc id="profile-description">{description}</desc>
  <defs>
    <linearGradient id="surface" x2="0%" y2="100%">
      <stop class="surface-top"/><stop class="surface-base" offset="1"/>
    </linearGradient>
    <radialGradient id="atmosphere">
      <stop class="signal-stop" stop-opacity=".13"/>
      <stop class="signal-stop" offset=".62" stop-opacity=".045"/>
      <stop class="signal-stop" offset="1" stop-opacity="0"/>
    </radialGradient>
    <radialGradient id="sweep-fill">
      <stop class="signal-stop" stop-opacity=".14"/>
      <stop class="signal-stop" offset=".45" stop-opacity=".05"/>
      <stop class="signal-stop" offset="1" stop-opacity="0"/>
    </radialGradient>
    <linearGradient id="rules">
      <stop class="edge-stop" stop-opacity=".35"/>
      <stop class="edge-stop" offset=".3"/>
      <stop class="edge-stop" offset=".7"/>
      <stop class="edge-stop" offset="1" stop-opacity=".35"/>
    </linearGradient>
    <pattern id="texture" width="24" height="24" patternUnits="userSpaceOnUse">
      <path class="grid" d="M0 0H24M0 0V24" fill="none" stroke-width=".7"/>
    </pattern>
    <clipPath id="panel-shape"><rect x="1" y="1" width="{width-2}" height="{height-2}" rx="25"/></clipPath>
  </defs>
  <style>
    svg {{
      --ink: #eaf2ed; --muted: #a7b7b1; --signal: #a8d5c3; --edge: #344740;
      --top: #151d1d; --base: #0e1316; --grid: #26352f; --bar: #263a33;
      font: 16px 'Segoe UI', system-ui, sans-serif;
    }}
    .surface-top {{ stop-color: var(--top); }}
    .surface-base {{ stop-color: var(--base); }}
    .signal-stop {{ stop-color: var(--signal); }}
    .edge-stop {{ stop-color: var(--edge); }}
    .frame {{ stroke: var(--edge); stroke-width: 1; }}
    .grid {{ stroke: var(--grid); opacity: .38; }}
    .prompt, .profile-cursor {{ fill: var(--signal); }}
    .prompt, .skills, .metric-value, .language-value, .meta, .month-label {{
      font-family: ui-monospace, Consolas, 'Liberation Mono', monospace;
    }}
    .prompt {{ font-size: 15px; letter-spacing: 2.8px; font-weight: 600; }}
    .headline {{ fill: var(--ink); font-size: {37 if mobile else 44}px; font-weight: 630; letter-spacing: -1.3px; animation: signal-glitch 13s step-end infinite; }}
    .skills {{ fill: var(--muted); font-size: 15px; letter-spacing: 1.15px; }}
    .section-title {{ fill: var(--signal); font-size: 19px; font-weight: 620; letter-spacing: -.15px; }}
    .metric-label, .language-label {{ fill: var(--ink); font-size: 15px; }}
    .metric-value, .language-value {{ fill: var(--ink); font-size: 14px; font-variant-numeric: tabular-nums; }}
    .meta {{ fill: var(--muted); font-size: 13px; }}
    .month-track, .month-arc {{ fill: none; stroke-width: 3; }}
    .month-track {{ stroke: var(--bar); }}
    .month-arc {{ stroke: var(--signal); stroke-linecap: round; animation: arc-in 950ms 170ms ease-out both; }}
    .month-value {{ fill: var(--ink); font-size: 26px; font-weight: 670; font-variant-numeric: tabular-nums; }}
    .month-label {{ fill: var(--muted); font-size: 12px; }}
    .language-bar {{ transform-box: fill-box; transform-origin: left center; animation: bar-in 650ms 230ms ease-out both; }}
    .language-track {{ fill: var(--bar); }}
    .row {{ animation: appear 390ms ease-out both; }}
    .identity {{ animation: settle 760ms 80ms ease-out both; }}
    .eye-line {{ fill: none; stroke: var(--ink); stroke-width: 2.2; stroke-linecap: round; stroke-linejoin: round; }}
    .eye-line > * {{ animation: eye-in 920ms cubic-bezier(.2,.7,.2,1) both; }}
    .eye-pupil {{ fill: var(--signal); animation: pupil-in 380ms 620ms ease-out both; }}
    .signature {{ fill: var(--muted); font-size: 13px; letter-spacing: .22px; }}
    .sweep {{ animation: sweep 13s ease-in-out infinite; }}
    .profile-cursor {{ animation: cursor-in 6s ease-in-out infinite; }}
    @keyframes appear {{ from {{ opacity: 0; }} }}
    @keyframes settle {{ from {{ opacity: 0; transform: translateY(5px); }} }}
    @keyframes eye-in {{ from {{ opacity: 0; stroke-dasharray: 0 100; }} to {{ opacity: 1; stroke-dasharray: 100 0; }} }}
    @keyframes pupil-in {{ from {{ opacity: 0; }} }}
    @keyframes bar-in {{ from {{ transform: scaleX(0); }} }}
    @keyframes arc-in {{ from {{ stroke-dasharray: 0 100; }} }}
    @keyframes cursor-in {{ 0%, 100% {{ opacity: .35; }} 50% {{ opacity: .85; }} }}
    @keyframes signal-glitch {{
      0%, 29%, 32%, 100% {{ transform: translateX(0); filter: none; }}
      30% {{ transform: translateX(1.4px); filter: drop-shadow(-2px 0 var(--signal)); }}
      31% {{ transform: translateX(-1px); filter: drop-shadow(1px 0 var(--signal)); }}
    }}
    @keyframes sweep {{
      0%, 12% {{ opacity: 0; transform: translateX(0); }}
      23% {{ opacity: 1; }}
      48% {{ opacity: .72; }}
      61%, 100% {{ opacity: 0; transform: translateX({width + 410}px); }}
    }}
    @media (prefers-color-scheme: light) {{
      svg {{
        --ink: #17251e; --muted: #485d51; --signal: #1b634c; --edge: #b8c9bf;
        --top: #f0f7f2; --base: #f9fbf9; --grid: #d9e6dd; --bar: #d7e7dd;
      }}
    }}
    @media (prefers-reduced-motion: reduce) {{
      .row, .identity, .headline, .eye-line > *, .eye-pupil, .profile-cursor, .month-arc, .language-bar {{ animation: none; }}
      .sweep {{ display: none; }}
    }}
  </style>
  <g aria-hidden="true">
    <rect class="frame" x="1" y="1" width="{width-2}" height="{height-2}" rx="25" fill="url(#surface)"/>
    <g clip-path="url(#panel-shape)">
      <rect x="1" y="1" width="{width-2}" height="{height-2}" fill="url(#texture)"/>
      <ellipse cx="{width * .38}" cy="91" rx="{width * .57}" ry="224" fill="url(#atmosphere)"/>
      <g class="sweep">
        <ellipse cx="-180" cy="{height / 2}" rx="150" ry="{height * .77}" fill="url(#sweep-fill)" transform="rotate(23 -180 {height / 2})"/>
      </g>
    </g>
    <path d="{separator}" fill="none" stroke="url(#rules)" stroke-width="1"/>
  </g>
  {eye}
  <g class="identity"{anchor}>
    <text class="prompt" x="{identity_x}" y="{prompt_y}">&gt; CORVO</text>
    <text class="headline" x="{identity_x}" y="{headline_y}">Software Developer</text>
    <text class="skills" x="{identity_x}" y="{skills_y}">C++ · Python · Rust</text>{cursor}
  </g>
  {stats}
  {legend}
  <text class="signature" x="{width / 2}" y="{footer_y}" text-anchor="middle">Designed &amp; Developed by CORVO</text>
</svg>
'''
