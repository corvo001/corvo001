"""Refresh the aggregate cards locally with the profile owner's GitHub CLI session."""

import argparse
import json
import subprocess
from collections import defaultdict
from datetime import date, timedelta
from pathlib import Path
from xml.etree import ElementTree

from render_languages import render_languages


COMMIT_WINDOW_DAYS = 365


ACCOUNT_QUERY = """
query($endCursor: String) {
  viewer {
    login
    repositories(ownerAffiliations: [OWNER], first: 25, after: $endCursor) {
      pageInfo { hasNextPage endCursor }
      totalCount
      nodes {
        isFork
        stargazerCount
        languages(first: 100) {
          totalSize
          pageInfo { hasNextPage }
          edges { size node { name color } }
        }
      }
    }
  }
}
"""

def github(*args):
    result = subprocess.run(
        ["gh", "api", "--hostname", "github.com", *args],
        capture_output=True,
        text=True,
    )
    if result.returncode:
        raise SystemExit("GitHub API request failed. Check the profile owner's GitHub CLI session.")
    return json.loads(result.stdout)


def verify_pages(pages, count, expected):
    if count != expected or pages[-1]["pageInfo"]["hasNextPage"]:
        raise SystemExit("GitHub returned an incomplete result. The published cards were preserved.")


def count_commits(login, start, end):
    result = github(
        "search/commits", "-X", "GET", "-F", "per_page=1",
        "-f", f"q=author:{login} author-date:{start}..{end}",
        "--jq", "{total_count,incomplete_results}",
    )
    if result["incomplete_results"]:
        raise SystemExit("The authenticated commit search was incomplete.")
    return result["total_count"]


def render_account(commits, monthly_commits, stars, snapshot):
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="467" height="195" viewBox="0 0 467 195" role="img" aria-labelledby="title description">
  <title id="title">Daniel Cuervo's GitHub Stats</title>
  <desc id="description">{stars:,} total stars earned across owned repositories. {commits:,} GitHub-indexed commits in the last {COMMIT_WINDOW_DAYS} days across accessible public and private repositories. {monthly_commits:,} commits in {snapshot:%B %Y} through {snapshot:%d %b %Y}.</desc>
  <style>
    text {{ font: 14px 'Segoe UI', Ubuntu, sans-serif; fill: #c9d1d9; }}
    .header {{ fill: #58a6ff; font-size: 18px; font-weight: 600; }}
    .caption {{ fill: #a2acb9; font-size: 12px; }}
    .icon {{ fill: #58a6ff; }}
    .line-icon {{ fill: none; stroke: #58a6ff; stroke-width: 1.25; stroke-linecap: round; stroke-linejoin: round; }}
    .stat {{ font-weight: 600; }}
    .value, .monthly {{ font-weight: 700; font-variant-numeric: tabular-nums; }}
    .monthly {{ font-size: 24px; }}
    .ring {{ fill: none; stroke: #58a6ff; stroke-width: 6; }}
    .ring-accent {{ stroke-opacity: .8; stroke-linecap: round; animation: draw 1s ease-out both; }}
    .reading {{ animation: appear 350ms 150ms ease-out both; }}
    @keyframes draw {{ from {{ stroke-dasharray: 0 100; }} }}
    @keyframes appear {{ from {{ opacity: 0; }} to {{ opacity: 1; }} }}
    @media (prefers-color-scheme: light) {{
      text {{ fill: #24292f; }}
      .header, .icon {{ fill: #0550ae; }}
      .caption {{ fill: #57606a; }}
      .ring, .line-icon {{ stroke: #0969da; }}
    }}
    @media (prefers-reduced-motion: reduce) {{ .reading, .ring-accent {{ animation: none; }} }}
  </style>
  <text class="header" x="25" y="35">Daniel Cuervo's GitHub Stats</text>
  <g class="reading">
    <svg class="line-icon" x="25" y="55" width="16" height="16" viewBox="0 0 16 16" aria-hidden="true">
      <path d="M8 1 10.1 5.5 15 6.1 11.4 9.5 12.3 14.5 8 12.1 3.7 14.5 4.6 9.5 1 6.1 5.9 5.5Z"/>
    </svg>
    <text class="stat" x="50" y="67.5">Total Stars Earned</text>
    <text class="value" x="270" y="67.5" text-anchor="end">{stars:,}</text>
    <svg class="icon" x="25" y="80" width="16" height="16" viewBox="0 0 16 16">
      <path d="M1.643 3.143L.427 1.927A.25.25 0 000 2.104V5.75c0 .138.112.25.25.25h3.646a.25.25 0 00.177-.427L2.715 4.215a6.5 6.5 0 11-1.18 4.458.75.75 0 10-1.493.154 8.001 8.001 0 101.6-5.684zM7.75 4a.75.75 0 01.75.75v2.992l2.028.812a.75.75 0 01-.557 1.392l-2.5-1A.75.75 0 017 8.25v-3.5A.75.75 0 017.75 4z"/>
    </svg>
    <text class="stat" x="50" y="92.5">Commits (last {COMMIT_WINDOW_DAYS} days)</text>
    <text class="value" x="270" y="92.5" text-anchor="end">{commits:,}</text>
    <g class="line-icon" aria-hidden="true">
      <path d="M28 107h10v12H28a2 2 0 0 1-2-2v-8a2 2 0 0 1 2-2Zm-2 9h12"/>
      <rect x="26" y="133" width="13" height="11" rx="1.5"/>
      <path d="M29 131v4m7-4v4m-10 2h13"/>
    </g>
    <text class="stat" x="50" y="117.5">Repositories</text>
    <text class="stat" x="270" y="117.5" text-anchor="end">Public + private</text>
    <text class="stat" x="50" y="142.5">Snapshot</text>
    <text class="stat" x="270" y="142.5" text-anchor="end">{snapshot:%d %b %Y}</text>
  </g>
  <circle class="ring" cx="380.5" cy="110.5" r="40" stroke-opacity=".2"/>
  <circle class="ring ring-accent" cx="380.5" cy="110.5" r="40" pathLength="100"
    stroke-dasharray="18 100" transform="rotate(-90 380.5 110.5)"/>
  <g class="reading" text-anchor="middle">
    <text class="monthly" x="380.5" y="111">{monthly_commits:,}</text>
    <text class="caption" x="380.5" y="127">{snapshot:%b} commits</text>
  </g>
</svg>
'''


def run(login, output_dir):
    today = date.today()
    start = today - timedelta(days=COMMIT_WINDOW_DAYS - 1)
    pages = [
        page["data"]["viewer"]
        for page in github("graphql", "--paginate", "--slurp", "-f", f"query={ACCOUNT_QUERY}")
    ]
    account = pages[0]
    if account["login"].lower() != login.lower():
        raise SystemExit("Sign in to GitHub CLI as the profile owner before refreshing the cards.")

    repo_pages = [page["repositories"] for page in pages]
    repos = [repo for page in repo_pages for repo in page["nodes"]]
    verify_pages(repo_pages, len(repos), repo_pages[0]["totalCount"])
    stars = sum(repo["stargazerCount"] for repo in repos)
    language_sizes = defaultdict(int)
    language_colors = {}
    for repo in repos:
        if repo["isFork"]:
            continue
        languages = repo["languages"]
        edges = languages["edges"]
        if languages["pageInfo"]["hasNextPage"] or sum(edge["size"] for edge in edges) != languages["totalSize"]:
            raise SystemExit("A language breakdown was incomplete. The published cards were preserved.")
        for edge in edges:
            name = edge["node"]["name"]
            language_sizes[name] += edge["size"]
            language_colors[name] = edge["node"]["color"]

    languages_svg = render_languages(
        ({"name": name, "color": language_colors[name], "bytes": size}
         for name, size in language_sizes.items()),
        today,
    )

    commits = count_commits(login, start, today)
    monthly_commits = count_commits(login, today.replace(day=1), today)
    account_svg = render_account(commits, monthly_commits, stars, today)
    ElementTree.fromstring(account_svg)
    ElementTree.fromstring(languages_svg)
    output_dir.mkdir(parents=True, exist_ok=True)
    (output_dir / "github-account.svg").write_text(account_svg, encoding="utf-8")
    (output_dir / "top-languages.svg").write_text(languages_svg, encoding="utf-8")
    print(f"Snapshot {today}: {commits:,} indexed commits over 365 days, "
          f"{monthly_commits:,} this month, {stars:,} stars earned, {len(language_sizes)} languages.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("login", help="Profile owner's GitHub login")
    parser.add_argument("--output-dir", type=Path,
                        default=Path(__file__).resolve().parents[2] / "assets")
    args = parser.parse_args()
    run(args.login, args.output_dir)
