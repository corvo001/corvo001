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


def render_account(commits, snapshot):
    average = commits / COMMIT_WINDOW_DAYS
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="467" height="195" viewBox="0 0 467 195" role="img" aria-labelledby="title description">
  <title id="title">Commit Activity</title>
  <desc id="description">{commits:,} GitHub-indexed commits in the last {COMMIT_WINDOW_DAYS} days, on default branches of accessible public and private repositories. Average: {average:.2f} commits per day. Authenticated snapshot from {snapshot}.</desc>
  <style>
    text {{ font: 14px 'Segoe UI', Ubuntu, sans-serif; fill: #c9d1d9; text-anchor: middle; }}
    .header {{ fill: #58a6ff; font-size: 18px; font-weight: 600; }}
    .caption {{ fill: #a2acb9; font-size: 11px; }}
    .value, .average {{ font-weight: 700; font-variant-numeric: tabular-nums; }}
    .value {{ font-size: 41px; }}
    .average {{ font-size: 25px; }}
    .ring {{ fill: none; stroke: #58a6ff; stroke-width: 4; }}
    .ring-outline {{ stroke-opacity: .8; animation: draw 900ms ease-out both; }}
    .reading {{ animation: appear 350ms ease-out both; }}
    @keyframes draw {{ from {{ stroke-dashoffset: 100; }} to {{ stroke-dashoffset: 0; }} }}
    @keyframes appear {{ from {{ opacity: 0; }} to {{ opacity: 1; }} }}
    @media (prefers-color-scheme: light) {{
      text {{ fill: #24292f; }}
      .header {{ fill: #0550ae; }}
      .caption {{ fill: #57606a; }}
      .ring {{ stroke: #0969da; }}
    }}
    @media (prefers-reduced-motion: reduce) {{ .reading, .ring-outline {{ animation: none; }} }}
  </style>
  <text class="header" x="233.5" y="35">Commit Activity</text>
  <g class="reading">
    <text class="value" x="143" y="101">{commits:,}</text>
    <text x="143" y="122">Indexed commits · last {COMMIT_WINDOW_DAYS} days</text>
    <text class="average" x="324" y="100">{average:.2f}</text>
    <text class="caption" x="324" y="117">avg. commits/day</text>
  </g>
  <circle class="ring" cx="324" cy="98" r="43" stroke-opacity=".18"/>
  <circle class="ring ring-outline" cx="324" cy="98" r="43" pathLength="100"
    stroke-dasharray="100" transform="rotate(-90 324 98)"/>
  <text class="caption" x="233.5" y="163">Public and private repositories · default branches</text>
  <text class="caption" x="233.5" y="180">Snapshot {snapshot:%d %b %Y}</text>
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

    commit_result = github(
        "search/commits", "-X", "GET", "-F", "per_page=1",
        "-f", f"q=author:{login} author-date:{start}..{today}",
        "--jq", "{total_count,incomplete_results}",
    )
    if commit_result["incomplete_results"]:
        raise SystemExit("The authenticated commit search was incomplete.")
    commits = commit_result["total_count"]
    account_svg = render_account(commits, today)
    ElementTree.fromstring(account_svg)
    ElementTree.fromstring(languages_svg)
    output_dir.mkdir(parents=True, exist_ok=True)
    (output_dir / "github-account.svg").write_text(account_svg, encoding="utf-8")
    (output_dir / "top-languages.svg").write_text(languages_svg, encoding="utf-8")
    print(f"Snapshot {today}: {commits:,} indexed commits, {len(language_sizes)} languages.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("login", help="Profile owner's GitHub login")
    parser.add_argument("--output-dir", type=Path,
                        default=Path(__file__).resolve().parents[2] / "assets")
    args = parser.parse_args()
    run(args.login, args.output_dir)
