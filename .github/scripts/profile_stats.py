"""Render a summary of public GitHub activity for the profile README."""

import json
import os
from pathlib import Path
from urllib.parse import quote, urlencode
from urllib.request import Request, urlopen
from xml.sax.saxutils import escape


def github_api(path, **params):
    url = f"https://api.github.com/{path}"
    if params:
        url += "?" + urlencode(params)
    request = Request(
        url,
        headers={
            "Accept": "application/vnd.github+json",
            "Authorization": f"Bearer {os.environ['GH_TOKEN']}",
            "X-GitHub-Api-Version": "2022-11-28",
        },
    )
    with urlopen(request, timeout=30) as response:
        return json.load(response), response.headers.get("Link", "")


def count_search(resource, query):
    result, _ = github_api(f"search/{resource}", q=query, per_page=1)
    if result["incomplete_results"]:
        raise RuntimeError(f"GitHub returned incomplete search results for {query}")
    return result["total_count"]


def main():
    owner = os.environ["PROFILE_OWNER"]
    user_path = f"users/{quote(owner, safe='')}"
    user, _ = github_api(user_path)
    stars = 0
    page = 1
    while True:
        repositories, links = github_api(
            f"{user_path}/repos", type="owner", per_page=100, page=page
        )
        stars += sum(repo["stargazers_count"] for repo in repositories if not repo["fork"])
        if 'rel="next"' not in links:
            break
        page += 1

    public_activity = f"author:{owner} is:public"
    rows = (
        ("Estrelas recebidas", stars),
        ("Commits públicos", count_search("commits", public_activity)),
        ("Pull requests públicos", count_search("issues", f"{public_activity} is:pr")),
        ("Issues públicas", count_search("issues", f"{public_activity} is:issue")),
        ("Repositórios públicos", user["public_repos"]),
    )
    title = f"Estatísticas de {owner}"
    description = ", ".join(f"{label}: {value}" for label, value in rows)
    labels = []
    for index, (label, value) in enumerate(rows):
        y = 66 + index * 24
        labels.append(
            f'<text x="20" y="{y}">{escape(label)}</text>'
            f'<text x="308" y="{y}" text-anchor="end">{value}</text>'
        )

    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="328" height="185" viewBox="0 0 328 185" role="img">
      <title>{escape(title)}</title>
      <desc>{escape(description)}</desc>
      <rect x="0.5" y="0.5" width="327" height="184" rx="8" fill="#282a36" stroke="#6272a4"/>
      <text x="20" y="34" fill="#ff79c6" font-family="system-ui, sans-serif" font-size="18" font-weight="600">{escape(title)}</text>
      <g fill="#f8f8f2" font-family="system-ui, sans-serif" font-size="14">
        {"".join(labels)}
      </g>
    </svg>
    """
    target = Path("profile/stats.svg")
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(svg, encoding="utf-8")


if __name__ == "__main__":
    main()
