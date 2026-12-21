"""Refresh the Latest section of README.md with recent public project activity.

Lists the newest releases from the owner's public, non-fork repositories,
plus public repositories pushed in the last 30 days. Leaves the README
untouched when nothing is found, so the current list is never wiped.
"""
import datetime as dt
import json
import os
import re
import urllib.request

USER = os.environ.get("GH_USER", "YovelBecker")
TOKEN = os.environ.get("GITHUB_TOKEN", "")
README = "README.md"
START, END = "<!-- LATEST:START -->", "<!-- LATEST:END -->"
MAX_ITEMS = 5


def get(url):
    req = urllib.request.Request(url, headers={"Accept": "application/vnd.github+json"})
    if TOKEN:
        req.add_header("Authorization", f"Bearer {TOKEN}")
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.load(resp)


def main():
    repos = get(f"https://api.github.com/users/{USER}/repos?type=owner&sort=pushed&per_page=100")
    repos = [r for r in repos if not r["fork"] and r["name"].lower() != USER.lower()]
    items = []
    for repo in repos[:20]:
        releases = get(f"https://api.github.com/repos/{USER}/{repo['name']}/releases?per_page=1")
        if releases:
            rel = releases[0]
            items.append((rel["published_at"], f"- [{repo['name']} {rel['tag_name']}]({rel['html_url']}) released"))
    cutoff = dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=30)
    for repo in repos:
        pushed = dt.datetime.fromisoformat(repo["pushed_at"].replace("Z", "+00:00"))
        if pushed >= cutoff:
            items.append((repo["pushed_at"], f"- Updated [{repo['name']}]({repo['html_url']})"))
    if not items:
        print("No recent public activity found; leaving README as is.")
        return
    items.sort(reverse=True)
    lines, seen = [], set()
    for _, line in items:
        if line not in seen:
            seen.add(line)
            lines.append(line)
    block = "\n".join(lines[:MAX_ITEMS])
    text = open(README, encoding="utf-8").read()
    new = re.sub(re.escape(START) + r".*?" + re.escape(END), f"{START}\n{block}\n{END}", text, flags=re.S)
    if new != text:
        open(README, "w", encoding="utf-8").write(new)
        print("README updated.")


if __name__ == "__main__":
    main()
