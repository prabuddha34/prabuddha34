"""Draws streak.svg from GitHub's official API. Standard library only."""
import json, os, urllib.request
from datetime import date, datetime, timedelta, timezone

USER = "prabuddha34"


def ask(query, **variables):
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        json.dumps({"query": query, "variables": variables}).encode(),
        {"Authorization": "bearer " + os.environ["GITHUB_TOKEN"]})
    with urllib.request.urlopen(req) as r:
        out = json.load(r)
    if "errors" in out:
        raise SystemExit(out["errors"])
    return out["data"]["user"]


def fetch():
    years = ask("query($u:String!){user(login:$u){contributionsCollection{contributionYears}}}",
                u=USER)["contributionsCollection"]["contributionYears"]
    q = """query($u:String!,$a:DateTime!,$b:DateTime!){user(login:$u){contributionsCollection(from:$a,to:$b){
      totalCommitContributions totalPullRequestContributions totalIssueContributions
      contributionCalendar{totalContributions weeks{contributionDays{date contributionCount}}}}}}"""
    days, totals = {}, [0, 0, 0, 0]  # all, commits, PRs, issues
    for y in years:
        c = ask(q, u=USER, a=f"{y}-01-01T00:00:00Z", b=f"{y}-12-31T23:59:59Z")["contributionsCollection"]
        cal = c["contributionCalendar"]
        for i, n in enumerate([cal["totalContributions"], c["totalCommitContributions"],
                               c["totalPullRequestContributions"], c["totalIssueContributions"]]):
            totals[i] += n
        for w in cal["weeks"]:
            for d in w["contributionDays"]:
                days[date.fromisoformat(d["date"])] = d["contributionCount"]
    return days, totals


def streaks(days, today):
    longest = run = 0
    for d in sorted(x for x in days if x <= today):
        run = run + 1 if days[d] else 0
        longest = max(longest, run)
    d = today if days.get(today) else today - timedelta(1)  # today isn't over yet
    current = 0
    while days.get(d):
        current += 1
        d -= timedelta(1)
    return current, longest


def draw(days, totals, today):
    current, longest = streaks(days, today)
    svg = ['<svg xmlns="http://www.w3.org/2000/svg" width="720" height="290" font-family="Segoe UI,sans-serif">',
           '<rect width="720" height="290" rx="12" fill="#0d1117"/>']

    def text(x, y, s, size, colour="#e6edf3"):
        svg.append(f'<text x="{x}" y="{y}" font-size="{size}" fill="{colour}" text-anchor="middle">{s}</text>')

    for x, value, label in [(120, totals[0], "Total contributions"),
                            (360, current, "Current streak (days)"),
                            (600, longest, "Longest streak (days)")]:
        text(x, 55, value, 38, "#ffa657" if x == 360 else "#58a6ff")
        text(x, 80, label, 14, "#8b949e")
    text(360, 115, f"Commits {totals[1]}  ·  Pull requests {totals[2]}  ·  Issues {totals[3]}", 15)

    start = today - timedelta(days=(today.weekday() + 1) % 7 + 52 * 7)  # a Sunday
    for i in range((today - start).days + 1):
        n = days.get(start + timedelta(i), 0)
        colour = ["#161b22", "#0e4429", "#006d32", "#26a641", "#39d353"][0 if n == 0 else min(4, 1 + n // 3)]
        svg.append(f'<rect x="{37 + i // 7 * 12.2:.1f}" y="{140 + i % 7 * 12}" width="10" height="10" rx="2" fill="{colour}"/>')
    text(360, 260, f"Last 12 months · updated {today}", 12, "#8b949e")
    return "".join(svg) + "</svg>"


if __name__ == "__main__":
    days, totals = fetch()
    open("streak.svg", "w", encoding="utf-8").write(draw(days, totals, datetime.now(timezone.utc).date()))
