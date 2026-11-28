"""Refresh the aggregate cards locally with the profile owner's GitHub CLI session."""

import argparse
import json
import subprocess
from collections import defaultdict
from datetime import date, timedelta
from pathlib import Path
from xml.etree import ElementTree

from render_languages import render_languages


ACCOUNT_QUERY = """
query($endCursor: String) {
  viewer {
    login
    followers { totalCount }
    issues { totalCount }
    pullRequests { totalCount }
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

REVIEW_QUERY = """
query($search: String!, $login: String!, $endCursor: String) {
  search(type: ISSUE, query: $search, first: 50, after: $endCursor) {
    issueCount
    pageInfo { hasNextPage endCursor }
    nodes {
      ... on PullRequest {
        reviews(author: $login, first: 100) {
          pageInfo { hasNextPage }
          nodes { submittedAt }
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


def estimate_rank(commits, pull_requests, issues, reviews, stars, followers):
    # GitHub Stats Extended 2.1.5 yearly estimator. This score is not a percentile.
    activity = (
        (commits, 250, 2), (pull_requests, 50, 3), (issues, 25, 1), (reviews, 2, 1)
    )
    points = sum(weight * (1 - 2 ** (-count / median)) for count, median, weight in activity)
    points += 4 * stars / (stars + 50) + followers / (followers + 10)
    remaining = 1 - points / 12
    grade_limits = zip(
        (1, 12.5, 25, 37.5, 50, 62.5, 75, 87.5, 100),
        ("S", "A+", "A", "A-", "B+", "B", "B-", "C+", "C"),
    )
    grade = next(grade for limit, grade in grade_limits if remaining * 100 <= limit)
    return grade, (1 - remaining) * 100


def render_account(commits, grade, score, snapshot):
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="467" height="195" viewBox="0 0 467 195" role="img" aria-labelledby="title description">
  <title id="title">Commit Activity</title>
  <desc id="description">{commits:,} GitHub-indexed commits in the last 365 days. Includes accessible public and private repositories. Estimated Stats Extended grade {grade}. Authenticated snapshot from {snapshot}.</desc>
  <style>
    text {{ font: 14px 'Segoe UI', Ubuntu, sans-serif; fill: #c9d1d9; }}
    .header {{ fill: #58a6ff; font-size: 18px; font-weight: 600; }}
    .caption {{ fill: #a2acb9; font-size: 11px; }}
    .value {{ font-size: 32px; font-weight: 700; font-variant-numeric: tabular-nums; }}
    .grade {{ font-size: 24px; font-weight: 700; }}
    .ring {{ stroke: #58a6ff; }}
    .progress {{ animation: draw 900ms ease-out both; }}
    .reading {{ animation: appear 350ms ease-out both; }}
    @keyframes draw {{ from {{ stroke-dasharray: 0 100; }} }}
    @keyframes appear {{ from {{ opacity: 0; }} to {{ opacity: 1; }} }}
    @media (prefers-color-scheme: light) {{
      text {{ fill: #24292f; }}
      .header {{ fill: #0550ae; }}
      .caption {{ fill: #57606a; }}
      .ring {{ stroke: #0969da; }}
    }}
    @media (prefers-reduced-motion: reduce) {{ .progress, .reading {{ animation: none; }} }}
  </style>
  <text class="header" x="25" y="35">Commit Activity</text>
  <g class="reading">
    <text class="value" x="25" y="98">{commits:,}</text>
    <text x="25" y="125">Indexed commits · last 365 days</text>
  </g>
  <circle class="ring" cx="375" cy="103" r="40" fill="none" stroke-opacity=".20" stroke-width="5"/>
  <circle class="ring progress" cx="375" cy="103" r="40" fill="none" stroke-width="5"
    stroke-linecap="round" pathLength="100" stroke-dasharray="{score:.3f} 100"
    transform="rotate(-90 375 103)" opacity="{int(score > 0)}"/>
  <text class="grade" x="375" y="105" text-anchor="middle">{grade}</text>
  <text class="caption" x="375" y="122" text-anchor="middle">est. rank</text>
  <text class="caption" x="25" y="172">Snapshot {snapshot:%d %b %Y}</text>
</svg>
'''


def run(login, output_dir):
    today = date.today()
    start = today - timedelta(days=364)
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
    review_pages = [
        page["data"]["search"]
        for page in github(
            "graphql", "--paginate", "--slurp", "-f", f"query={REVIEW_QUERY}",
            "-f", f"login={login}", "-f", f"search=is:pr reviewed-by:{login}",
        )
    ]
    reviewed = [node["reviews"] for page in review_pages for node in page["nodes"]]
    verify_pages(review_pages, len(reviewed), review_pages[0]["issueCount"])
    if any(pull["pageInfo"]["hasNextPage"] for pull in reviewed):
        raise SystemExit("GitHub returned an incomplete pull request review history.")
    reviews = sum(
        str(start) <= review["submittedAt"][:10] <= str(today)
        for pull in reviewed for review in pull["nodes"] if review["submittedAt"]
    )

    stars = sum(repo["stargazerCount"] for repo in repos)
    pull_requests = account["pullRequests"]["totalCount"]
    issues = account["issues"]["totalCount"]
    followers = account["followers"]["totalCount"]
    grade, score = estimate_rank(commits, pull_requests, issues, reviews, stars, followers)
    account_svg = render_account(commits, grade, score, today)
    ElementTree.fromstring(account_svg)
    ElementTree.fromstring(languages_svg)
    output_dir.mkdir(parents=True, exist_ok=True)
    (output_dir / "github-account.svg").write_text(account_svg, encoding="utf-8")
    (output_dir / "top-languages.svg").write_text(languages_svg, encoding="utf-8")
    print(f"Snapshot {today}: {commits:,} indexed commits, rank estimate {grade}, {len(language_sizes)} languages.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("login", help="Profile owner's GitHub login")
    parser.add_argument("--output-dir", type=Path,
                        default=Path(__file__).resolve().parents[2] / "assets")
    args = parser.parse_args()
    run(args.login, args.output_dir)
