"""Refresh the aggregate cards locally with the profile owner's GitHub CLI session."""

import argparse
import json
import subprocess
from collections import defaultdict
from datetime import date, timedelta
from pathlib import Path
from xml.etree import ElementTree

from profile_metrics import COMMIT_WINDOW_DAYS
from render_profile import render_profile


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


def run(login, output_dir):
    today = date.today()
    starts = {
        "year": today - timedelta(days=COMMIT_WINDOW_DAYS - 1),
        "month": today.replace(day=1),
        "week": today - timedelta(days=today.weekday()),
        "day": today,
    }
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

    languages = [
        {"name": name, "color": language_colors[name], "bytes": size}
        for name, size in language_sizes.items()
    ]
    totals_by_start = {start: count_commits(login, start, today) for start in dict.fromkeys(starts.values())}
    commits = totals_by_start[starts["year"]]
    periods = {name: totals_by_start[starts[name]] for name in ("month", "week", "day")}
    if max(periods.values()) > commits:
        raise SystemExit("A commit period exceeded the 365-day total. The published cards were preserved.")
    panels = {
        "corvo-profile.svg": render_profile(commits, periods, stars, today, languages),
        "corvo-profile-mobile.svg": render_profile(commits, periods, stars, today, languages, mobile=True),
    }
    for svg in panels.values():
        ElementTree.fromstring(svg)
    output_dir.mkdir(parents=True, exist_ok=True)
    for filename, svg in panels.items():
        (output_dir / filename).write_text(svg, encoding="utf-8")
    print(f"Snapshot {today}: {commits:,} indexed commits over 365 days, "
          f"{periods['month']:,} this month, {periods['week']:,} this week, {periods['day']:,} today, "
          f"{stars:,} stars earned, {len(language_sizes)} languages.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("login", help="Profile owner's GitHub login")
    parser.add_argument("--output-dir", type=Path,
                        default=Path(__file__).resolve().parents[2] / "assets")
    args = parser.parse_args()
    run(args.login, args.output_dir)
