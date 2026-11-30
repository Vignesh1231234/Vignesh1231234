import json
import os
from datetime import datetime, timezone
from urllib.request import Request, urlopen

LOGIN = "Vignesh1231234"


def github(path):
    headers = {
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
        "User-Agent": "vignesh-profile-terminal",
    }
    token = os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN")
    if token:
        headers["Authorization"] = f"Bearer {token}"
    with urlopen(Request("https://api.github.com" + path, headers=headers), timeout=25) as response:
        return json.load(response), response.headers.get("Link", "")


def snapshot():
    user, _ = github(f"/users/{LOGIN}")
    repos = []
    page = 1
    while True:
        batch, links = github(f"/users/{LOGIN}/repos?type=owner&per_page=100&page={page}")
        repos.extend(repo for repo in batch if not repo["private"])
        if 'rel="next"' not in links:
            break
        page += 1
    return {
        "repos": user["public_repos"],
        "followers": user["followers"],
        "stars": sum(repo["stargazers_count"] for repo in repos),
        "forks": sum(repo["forks_count"] for repo in repos),
        "date": datetime.now(timezone.utc).date().isoformat(),
    }
