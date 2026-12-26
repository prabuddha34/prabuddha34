#!/usr/bin/env python3
"""Draw your GitHub stats as stats.svg. Standard library only."""
import json, os, urllib.request
from html import escape

QUERY = """
query($login: String!, $after: String) {
  user(login: $login) {
    followers { totalCount }
    contributionsCollection {
      totalCommitContributions
      totalPullRequestContributions
      totalIssueContributions
      contributionCalendar { totalContributions }
    }
    repositories(first: 100, after: $after, ownerAffiliations: OWNER, isFork: false) {
      totalCount
      pageInfo { hasNextPage endCursor }
      nodes {
        stargazerCount
        languages(first: 20) { edges { size node { name color } } }
      }
    }
  }
}
"""

def fetch(login, token):
    stars, langs, after = 0, {}, None
    while True:
        body = json.dumps({"query": QUERY, "variables": {"login": login, "after": after}})
        req = urllib.request.Request("https://api.github.com/graphql", body.encode(),
                                     {"Authorization": f"Bearer {token}"})
        with urllib.request.urlopen(req, timeout=30) as res:
            data = json.load(res)
        if data.get("errors"):
            raise SystemExit(f"GitHub API error: {data['errors']}")
        user = data["data"]["user"]
        repos = user["repositories"]
        for repo in repos["nodes"]:
            stars += repo["stargazerCount"]
            for edge in repo["languages"]["edges"]:
                name = edge["node"]["name"]
                size, color = langs.get(name, (0, edge["node"]["color"] or "#888888"))
                langs[name] = (size + edge["size"], color)
        if not repos["pageInfo"]["hasNextPage"]:
            break
        after = repos["pageInfo"]["endCursor"]
    c = user["contributionsCollection"]
    stats = [("Commits", c["totalCommitContributions"]),
             ("Pull requests", c["totalPullRequestContributions"]),
             ("Issues", c["totalIssueContributions"]),
             ("Stars", stars),
             ("Repos", repos["totalCount"]),
             ("Followers", user["followers"]["totalCount"])]
    return c["contributionCalendar"]["totalContributions"], stats, langs

def render(login, total, stats, langs):
    out = ['<svg xmlns="http://www.w3.org/2000/svg" width="480" height="290" viewBox="0 0 480 290">',
           '<style>text{font-family:-apple-system,Segoe UI,Helvetica,Arial,sans-serif;fill:#14213d}'
           '.m{fill:#5b6478;font-size:13px}.n{font-size:22px;font-weight:600}.bg{fill:#fff;stroke:#d5dae3}'
           '@media(prefers-color-scheme:dark){text{fill:#e8ecf4}.m{fill:#98a2b8}.bg{fill:#121a2b;stroke:#2a3550}}</style>',
           '<rect class="bg" x=".5" y=".5" width="479" height="289" rx="10"/>',
           f'<text x="24" y="34" class="m">{escape(login)}</text>',
           f'<text x="24" y="78" style="font-size:40px;font-weight:700">{total:,}</text>',
           '<text x="24" y="99" class="m">contributions in the last year</text>']
    for i, (label, value) in enumerate(stats):
        x, y = 24 + (i % 3) * 152, 138 + (i // 3) * 50
        out.append(f'<text x="{x}" y="{y}" class="n">{value:,}</text><text x="{x}" y="{y+17}" class="m">{label}</text>')
    top = sorted(langs.items(), key=lambda kv: -kv[1][0])[:6]
    whole = sum(v[0] for v in langs.values()) or 1
    shown = sum(v[0] for _, v in top) or 1
    x = 24.0
    for _, (size, color) in top:
        w = 432 * size / shown
        out.append(f'<rect x="{x:.2f}" y="220" width="{w:.2f}" height="10" fill="{color}"/>')
        x += w
    for i, (name, (size, color)) in enumerate(top):
        lx, ly = 24 + (i % 3) * 152, 252 + (i // 3) * 22
        out.append(f'<circle cx="{lx+4}" cy="{ly-4}" r="4" fill="{color}"/>'
                   f'<text x="{lx+14}" y="{ly}" class="m">{escape(name[:13])} {100*size/whole:.0f}%</text>')
    return "\n".join(out + ["</svg>"])

if __name__ == "__main__":
    login, token = os.environ["GH_LOGIN"], os.environ["GH_TOKEN"]
    svg = render(login, *fetch(login, token))
    with open("stats.svg", "w", encoding="utf-8") as f:
        f.write(svg)
