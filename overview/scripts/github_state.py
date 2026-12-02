#!/usr/bin/env python3
"""
Print where a repo's work stands on GitHub, compactly: the Projects v2 board
cards that are in flight, and the open pull requests.

Usage:
    github_state.py                 Cards outside Backlog/Todo/Done, and open PRs
    github_state.py --all           Every column
    github_state.py --repo owner/name

Read-only. Board access needs the `read:project` scope (gh auth refresh -s
read:project), or PROJECTS_GH_TOKEN set to a token with Projects read access.
Without it the board section says so and the PR section still prints.
"""

import argparse
import json
import os
import re
import subprocess
import sys

QUIET_COLUMNS = {"backlog", "todo", "done"}

PROJECTS_QUERY = """
query($owner: String!, $name: String!) {
  repository(owner: $owner, name: $name) {
    projectsV2(first: 10) { nodes { id number title closed } }
  }
}
"""

ITEMS_QUERY = """
query($id: ID!, $cursor: String) {
  node(id: $id) {
    ... on ProjectV2 {
      items(first: 100, after: $cursor) {
        pageInfo { hasNextPage endCursor }
        nodes {
          fieldValueByName(name: "Status") {
            ... on ProjectV2ItemFieldSingleSelectValue { name }
          }
          content {
            ... on Issue { number title state updatedAt repository { nameWithOwner } }
          }
        }
      }
    }
  }
}
"""


class GhError(Exception):
    pass


def gh(args, env=None):
    proc = subprocess.run(["gh", *args], capture_output=True, text=True, env=env)
    if proc.returncode != 0:
        raise GhError((proc.stderr or proc.stdout).strip())
    return proc.stdout


def graphql(query, **variables):
    cmd = ["api", "graphql", "-f", f"query={query}"]
    for key, value in variables.items():
        if value is not None:
            cmd += ["-f", f"{key}={value}"]
    env = None
    if os.environ.get("PROJECTS_GH_TOKEN"):
        env = {**os.environ, "GH_TOKEN": os.environ["PROJECTS_GH_TOKEN"]}
    payload = json.loads(gh(cmd, env=env) or "{}")
    if payload.get("errors"):
        raise GhError("; ".join(e.get("message", "?") for e in payload["errors"]))
    return payload.get("data", {})


def board_cards(repo):
    """Return [(project label, {column: [issue, ...]})] for the repo's open boards."""
    owner, name = repo.split("/", 1)
    projects = graphql(PROJECTS_QUERY, owner=owner, name=name)["repository"]["projectsV2"]["nodes"]
    boards = []
    for project in projects:
        if project.get("closed"):
            continue
        columns = {}
        cursor = None
        while True:
            items = graphql(ITEMS_QUERY, id=project["id"], cursor=cursor)["node"]["items"]
            for item in items["nodes"]:
                issue = item.get("content") or {}
                if not issue.get("number"):
                    continue  # draft cards and pull requests
                if issue["repository"]["nameWithOwner"].lower() != repo.lower():
                    continue
                column = (item.get("fieldValueByName") or {}).get("name") or "No status"
                columns.setdefault(column, []).append(issue)
            if not items["pageInfo"]["hasNextPage"]:
                break
            cursor = items["pageInfo"]["endCursor"]
        boards.append((f"project #{project['number']} {project['title']}", columns))
    return boards


def ci_state(rollup):
    states = [(c.get("conclusion") or c.get("state") or c.get("status") or "").upper() for c in rollup or []]
    if not states:
        return "no CI"
    if any(s in ("PENDING", "QUEUED", "IN_PROGRESS", "EXPECTED", "WAITING", "REQUESTED", "") for s in states):
        running = True
    else:
        running = False
    # Green only for outcomes known to be fine; anything else (failure, startup
    # failure, timeout, a state added later) counts as red.
    if any(s not in ("SUCCESS", "NEUTRAL", "SKIPPED") for s in states if s not in
           ("PENDING", "QUEUED", "IN_PROGRESS", "EXPECTED", "WAITING", "REQUESTED", "")):
        return "CI red"
    return "CI running" if running else "CI green"


def linked_issues(pr):
    numbers = re.findall(r"(?i)\b(?:clos\w*|fix\w*|resolv\w*|see):?\s+#(\d+)", pr.get("body") or "")
    if not numbers:
        numbers = re.findall(r"#(\d+)", pr["title"])
    if not numbers:
        tail = re.search(r"-(\d+)$", pr["headRefName"])
        numbers = [tail.group(1)] if tail else []
    return ", ".join(f"#{n}" for n in dict.fromkeys(numbers)) or "no issue"


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--repo")
    parser.add_argument("--all", action="store_true", help="include Backlog, Todo and Done")
    args = parser.parse_args()

    try:
        repo = args.repo or gh(["repo", "view", "--json", "nameWithOwner", "-q", ".nameWithOwner"]).strip()
    except GhError as error:
        sys.exit(f"error: not in a GitHub repo, pass --repo owner/name ({error})")
    print(f"# {repo}\n")

    print("## Board")
    try:
        boards = board_cards(repo)
        if not boards:
            print("No Projects v2 board is linked to this repo.")
        for label, columns in boards:
            print(f"### {label}")
            shown = False
            for column, issues in columns.items():
                if not args.all and column.lower() in QUIET_COLUMNS:
                    continue
                shown = True
                print(f"{column}:")
                for issue in sorted(issues, key=lambda i: i["number"]):
                    closed = " (closed)" if issue["state"] == "CLOSED" else ""
                    print(f"  #{issue['number']} {issue['title']}{closed} [updated {issue['updatedAt'][:10]}]")
            if not shown:
                print("Nothing in flight.")
            quiet = {c: len(i) for c, i in columns.items() if c.lower() in QUIET_COLUMNS}
            if quiet and not args.all:
                print("Not listed: " + ", ".join(f"{c} {n}" for c, n in quiet.items()))
    except GhError as error:
        print(f"Board not readable: {error}")

    print("\n## Open pull requests")
    try:
        prs = json.loads(gh([
            "pr", "list", "--repo", repo, "--state", "open", "--limit", "100", "--json",
            "number,title,body,isDraft,headRefName,baseRefName,statusCheckRollup,updatedAt",
        ]))
    except GhError as error:
        sys.exit(f"error: could not list pull requests ({error})")
    if not prs:
        print("None.")
    for pr in sorted(prs, key=lambda p: p["number"]):
        draft = "draft" if pr["isDraft"] else "ready"
        print(
            f"PR #{pr['number']} ({draft}, {ci_state(pr['statusCheckRollup'])}, into {pr['baseRefName']}, "
            f"for {linked_issues(pr)}) {pr['title']} [updated {pr['updatedAt'][:10]}]"
        )


if __name__ == "__main__":
    main()
