"""Render the CORVO profile and its live aggregate statistics as one SVG."""

from html import escape

from profile_eye import render_eye
from profile_metrics import COMMIT_WINDOW_DAYS, render_languages, render_stats


def render_profile(commits, periods, stars, snapshot, languages, mobile=False):
    if mobile:
        width, height = 460, 636
        eye = render_eye(198, 30, 64, 124)
        identity_x = 230
        prompt_x, prompt_y, cursor_x = 223, 172, 274
        headline_y, skills_y = 211, 239
        anchor = ' text-anchor="middle"'
        stats_x, stats_y, stats_width = 41, 290, 378
        languages_x, languages_y, languages_width = 41, 469, 378
        identity_rule = "M41 265H419"
        stats_rules = "M41 451H419 M41 630H419"
    else:
        width, height = 900, 407
        eye = render_eye(112, 34, 75, 146)
        identity_x = 255
        prompt_x, prompt_y, cursor_x = identity_x, 71, 349
        headline_y, skills_y = 118, 152
        anchor = ""
        stats_x, stats_y, stats_width = 49, 235, 375
        languages_x, languages_y, languages_width = 491, 235, 360
        identity_rule = "M49 207H851"
        stats_rules = "M455 239V379 M49 401H851 M219 54V163"

    stats, monthly_share = render_stats(stats_x, stats_y, stats_width, commits, periods, stars, snapshot)
    legend, shares = render_languages(languages_x, languages_y, languages_width, languages)
    description = escape(
        "Daniel Cuervo, Software Developer · CORVO. "
        f"{stars:,} stars earned. {commits:,} indexed commits in the last {COMMIT_WINDOW_DAYS} days. "
        f"{periods['month']:,} commits in {snapshot:%B %Y} ({monthly_share:.1%} of the last {COMMIT_WINDOW_DAYS} days). "
        f"{shares} "
        f"Updated {snapshot:%d %b %Y}."
    )
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" aria-labelledby="profile-title profile-description">
  <title id="profile-title">Daniel Cuervo · CORVO</title>
  <desc id="profile-description">{description}</desc>
  <defs>
    <linearGradient id="rules">
      <stop class="edge-stop" stop-opacity=".35"/>
      <stop class="edge-stop" offset=".3"/>
      <stop class="edge-stop" offset=".7"/>
      <stop class="edge-stop" offset="1" stop-opacity=".35"/>
    </linearGradient>
  </defs>
  <style>
    :root {{ color-scheme: light dark; max-width: 100%; height: auto; }}
    svg {{
      --ink: #eaf2ed; --muted: #a7b7b1; --signal: #a8d5c3; --edge: #344740;
      --bar: #263a33;
      font: 16px 'Segoe UI', system-ui, sans-serif;
    }}
    .edge-stop {{ stop-color: var(--edge); }}
    .prompt, .profile-cursor {{ fill: var(--signal); }}
    .prompt, .skills, .section-title, .metric-value, .language-value, .meta, .month-label {{
      font-family: ui-monospace, Consolas, 'Liberation Mono', monospace;
    }}
    .prompt {{ font-size: 15px; letter-spacing: 2.8px; font-weight: 600; }}
    .headline {{ fill: var(--ink); font-size: {37 if mobile else 44}px; font-weight: 630; letter-spacing: -1.3px; animation: signal-glitch 13s step-end infinite; }}
    .skills {{ fill: var(--muted); font-size: 15px; letter-spacing: 1.15px; }}
    .section-title {{ fill: var(--signal); font-size: 15px; font-weight: 600; letter-spacing: 1.15px; }}
    .metric-label, .language-label {{ font-size: 15px; }}
    .metric-label, .language-value {{ fill: var(--muted); }}
    .metric-value, .language-label {{ fill: var(--ink); }}
    .metric-value, .language-value {{ font-size: 14px; font-variant-numeric: tabular-nums; }}
    .commit-total {{ font-size: 18px; font-weight: 650; }}
    .meta {{ fill: var(--muted); font-size: 13px; }}
    .month-track, .period-arc {{ fill: none; stroke-width: 3; }}
    .month-track {{ stroke: var(--bar); stroke-width: 2; }}
    .period-arc {{ stroke: var(--signal); stroke-linecap: round; animation: arc-in 950ms 170ms ease-out both; }}
    .month-value {{ fill: var(--ink); font-size: 26px; font-weight: 700; font-variant-numeric: tabular-nums; }}
    .month-label {{ fill: var(--muted); font-size: 12px; letter-spacing: .85px; }}
    .commit-period {{ display: none; cursor: pointer; text-decoration: none; }}
    #commits-month, .commit-period:target {{ display: inline; }}
    .commit-period:target ~ #commits-month {{ display: none; }}
    .commit-period:hover .month-value {{ fill: var(--signal); }}
    .commit-period:focus-visible .commit-hit {{ stroke: var(--signal); }}
    .language-bar {{ transform-box: fill-box; transform-origin: left center; animation: bar-in 650ms 230ms ease-out both; }}
    .language-track {{ fill: var(--bar); }}
    .row {{ animation: appear 390ms ease-out both; }}
    .identity {{ animation: settle 760ms 80ms ease-out both; }}
    .eye-line {{ fill: none; stroke: var(--ink); stroke-width: 2.2; stroke-linecap: round; stroke-linejoin: round; }}
    .eye-line > * {{ animation: eye-in 920ms cubic-bezier(.2,.7,.2,1) both; }}
    .eye-pupil {{
      fill: var(--signal);
      animation: pupil-in 380ms 620ms ease-out both, look-around 28s 1s ease-in-out infinite;
    }}
    .profile-cursor {{ animation: cursor-blink 1.1s step-end infinite; }}
    .rule-highlight {{
      fill: none;
      stroke: var(--signal);
      stroke-width: 1.3;
      stroke-linecap: round;
      opacity: 0;
      animation: rule-sweep 7s 1.3s ease-out infinite;
    }}
    @keyframes appear {{ from {{ opacity: 0; }} }}
    @keyframes settle {{ from {{ opacity: 0; transform: translateY(5px); }} }}
    @keyframes eye-in {{ from {{ opacity: 0; stroke-dasharray: 0 100; }} to {{ opacity: 1; stroke-dasharray: 100 0; }} }}
    @keyframes pupil-in {{ from {{ opacity: 0; }} }}
    /* Four distinct glances start seven seconds apart. */
    @keyframes look-around {{
      0%, 13.21%, 25%, 36.25%, 50%, 62.68%, 75%, 87.86%, 100% {{ transform: translate(0, 0); }}
      3.17%, 5.82% {{ transform: translate(5px, -.8px); }}
      8.72%, 10.44% {{ transform: translate(2px, 3.8px); }}
      27.4%, 29.11% {{ transform: translate(-4.4px, 1.25px); }}
      32.14%, 33.57% {{ transform: translate(.7px, -3.6px); }}
      52.86%, 56.25% {{ transform: translate(-.9px, 4.5px); }}
      58.04%, 59.86% {{ transform: translate(4.2px, 1.5px); }}
      78.57%, 81.43% {{ transform: translate(2.25px, -4.2px); }}
      83.39%, 85.71% {{ transform: translate(-3.7px, -.3px); }}
    }}
    @keyframes bar-in {{ from {{ transform: scaleX(0); }} }}
    @keyframes arc-in {{ from {{ stroke-dasharray: 0 100; }} }}
    @keyframes cursor-blink {{
      0%, 100% {{ opacity: 1; }}
      50% {{ opacity: 0; }}
    }}
    @keyframes signal-glitch {{
      0%, 29%, 32%, 100% {{ transform: translateX(0); filter: none; }}
      30% {{ transform: translateX(.9px); filter: drop-shadow(-1px 0 var(--signal)); }}
      31% {{ transform: translateX(-.6px); filter: drop-shadow(.75px 0 var(--signal)); }}
    }}
    @keyframes rule-sweep {{
      0% {{ opacity: 0; stroke-dashoffset: 8; }}
      5.8% {{ opacity: .62; }}
      20.71%, 100% {{ opacity: 0; stroke-dashoffset: -100; }}
    }}
    @media (prefers-color-scheme: light) {{
      svg {{
        --ink: #17251e; --muted: #485d51; --signal: #1b634c; --edge: #b8c9bf;
        --bar: #d7e7dd;
      }}
    }}
    @media (prefers-reduced-motion: reduce) {{
      .row, .identity, .headline, .eye-line > *, .eye-pupil, .profile-cursor,
      .period-arc, .language-bar, .rule-highlight {{ animation: none; }}
    }}
  </style>
  <path d="{identity_rule} {stats_rules}" fill="none" stroke="url(#rules)" stroke-width="1" aria-hidden="true"/>
  <path class="rule-highlight" d="{identity_rule}" pathLength="100" stroke-dasharray="7 100" aria-hidden="true"/>
  {eye}
  <g class="identity"{anchor}>
    <text class="prompt" x="{prompt_x}" y="{prompt_y}">&gt; CORVO</text>
    <rect class="profile-cursor" x="{cursor_x}" y="{prompt_y - 11}" width="7" height="12" rx="1" aria-hidden="true"/>
    <text class="headline" x="{identity_x}" y="{headline_y}">Software Developer</text>
    <text class="skills" x="{identity_x}" y="{skills_y}">C++ · Python · Rust</text>
  </g>
  {stats}
  {legend}
</svg>
'''
