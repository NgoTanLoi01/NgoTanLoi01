#!/usr/bin/env python3
"""Render local profile SVGs from GitHub GraphQL. No third-party Python packages."""
import argparse
import collections
import datetime as dt
import html
import json
import os
from pathlib import Path
import tempfile
import urllib.request
import urllib.error
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
FILES = ("github-stats.svg", "top-languages.svg", "contribution-graph.svg", "snake.svg")
BG, PANEL, EDGE, CYAN, PURPLE, TEXT, MUTED = "#080D1B", "#10182D", "#26365A", "#38BDF8", "#A78BFA", "#E2E8F0", "#94A3B8"
LEVELS = ["#17233B", "#1E4971", "#2563A6", "#38BDF8", "#A78BFA"]
LANG_COLORS = ["#38BDF8", "#A78BFA", "#818CF8", "#22D3EE", "#F0ABFC", "#64748B"]

def graphql(token, query, variables):
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": query, "variables": variables}).encode(),
        headers={"Authorization": "Bearer " + token, "Content-Type": "application/json",
                 "Accept": "application/json", "User-Agent": "NgoTanLoi01-profile-generator"},
    )
    try:
        with urllib.request.urlopen(req, timeout=45) as response:
            result = json.load(response)
    except urllib.error.HTTPError as e:
        raise RuntimeError(f"GitHub API HTTP {e.code}. Check token/permissions/rate limit.") from None
    if result.get("errors"):
        raise RuntimeError("GitHub GraphQL: " + "; ".join(e.get("message", "Unknown error") for e in result["errors"]))
    return result["data"]

USER_QUERY = """
query($login: String!) {
  user(login: $login) {
    login
    followers { totalCount }
    contributionsCollection {
      contributionCalendar {
        totalContributions
        weeks { contributionDays { date contributionCount weekday } }
      }
    }
  }
}
"""
REPO_QUERY = """
query($login: String!, $cursor: String) {
  user(login: $login) {
    repositories(first: 100, after: $cursor, privacy: PUBLIC, ownerAffiliations: [OWNER], isFork: false) {
      totalCount
      pageInfo { hasNextPage endCursor }
      nodes { stargazerCount primaryLanguage { name } }
    }
  }
}
"""

def fetch(token, login):
    user = graphql(token, USER_QUERY, {"login": login})["user"]
    if not user:
        raise RuntimeError("GitHub user not found")
    repos = []
    cursor = None
    while True:
        page = graphql(token, REPO_QUERY, {"login": login, "cursor": cursor})["user"]["repositories"]
        repos.extend(page["nodes"])
        if not page["pageInfo"]["hasNextPage"]:
            break
        next_cursor = page["pageInfo"]["endCursor"]
        if not next_cursor or next_cursor == cursor:
            raise RuntimeError("Invalid repository pagination")
        cursor = next_cursor
    return user, repos

def esc(value):
    return html.escape(str(value), quote=True)

def txt(x, y, value, size=13, color=TEXT, weight=400, anchor="start"):
    return f'<text x="{x}" y="{y}" font-size="{size}" fill="{color}" font-weight="{weight}" text-anchor="{anchor}">{esc(value)}</text>'

def rect(x, y, w, h, fill, radius=5, extra=""):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{radius}" fill="{fill}" {extra}/>'

def svg(w, h, title, content):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="{esc(title)}">'
            f'<title>{esc(title)}</title><defs><linearGradient id="accent"><stop stop-color="{CYAN}"/><stop offset="1" stop-color="{PURPLE}"/></linearGradient></defs>'
            f'<rect x="1" y="1" width="{w-2}" height="{h-2}" rx="16" fill="{BG}" stroke="{EDGE}"/>'
            f'{rect(18, 16, 42, 3, "url(#accent)", 2)}'
            f'<g font-family="Segoe UI, Arial, sans-serif">{content}</g></svg>\n')

def heading(title, subtitle):
    return txt(20, 43, title, 21, TEXT, 700) + txt(20, 64, subtitle, 12, MUTED)

def calendar_days(calendar):
    return [day for week in calendar["weeks"] for day in week["contributionDays"]]

def streaks(days):
    ordered = sorted(days, key=lambda d: d["date"])
    best = run = current = 0
    previous = None
    for day in ordered:
        date = dt.date.fromisoformat(day["date"])
        if previous and (date - previous).days != 1:
            run = 0
        run = run + 1 if day["contributionCount"] else 0
        best = max(best, run)
        previous = date
    # The most recent day can still be in progress; do not break a streak yet.
    if ordered and not ordered[-1]["contributionCount"]:
        ordered = ordered[:-1]
    previous = None
    for day in reversed(ordered):
        date = dt.date.fromisoformat(day["date"])
        if not day["contributionCount"] or (previous and (previous - date).days != 1):
            break
        current += 1
        previous = date
    return current, best

def stats(user, repos, calendar):
    current, best = streaks(calendar_days(calendar))
    values = [(calendar["totalContributions"], "Contributions / year"), (len(repos), "Original public repos"),
              (sum(repo["stargazerCount"] for repo in repos), "Stars on those repos"),
              (user["followers"]["totalCount"], "Followers")]
    out = heading("GitHub snapshot", "@" + user["login"] + "  /  profile & public repositories")
    for i, (value, label) in enumerate(values):
        x, y = 20 + (i % 2)*210, 78 + (i//2)*65
        out += rect(x,y,200,58,PANEL,8) + txt(x+12,y+25,f"{value:,}",23,CYAN if i%2==0 else PURPLE,700)
        out += txt(x+12,y+44,label,11,MUTED)
    out += txt(20,226,f"Current streak: {current}d  |  Longest in period: {best}d",11,MUTED)
    return svg(450,244,"GitHub snapshot",out)

def languages(repos):
    counts = collections.Counter(r["primaryLanguage"]["name"] for r in repos if r["primaryLanguage"])
    total = sum(counts.values())
    items = sorted(counts.items(), key=lambda v: (-v[1], v[0]))
    if len(items)>5:
        items = items[:5]+[("Other",sum(n for _,n in items[5:]))]
    out = heading("Language ecosystem","Original public repositories / primary language")
    if not total:
        out += txt(20,116,"No repository languages available.",15,MUTED)
    else:
        x = 20
        for i, (name,n) in enumerate(items):
            width = 410*n/total
            out += rect(round(x,2),80,round(width,2),13,LANG_COLORS[i],3)
            x += width
        for i,(name,n) in enumerate(items):
            y = 119+i*18
            out += rect(20,y-9,9,9,LANG_COLORS[i],2) + txt(35,y,name[:38],12,TEXT)
            out += txt(430,y,f"{n} repos · {100*n/total:.1f}%",12,MUTED,400,"end")
    out += txt(20,232,"Share by repository count, not code bytes.",11,MUTED)
    return svg(450,244,"Primary repository languages",out)

def grid(calendar, x0=40, y0=96):
    weeks = calendar["weeks"]
    step = min(15, 840/max(1,len(weeks)))
    max_count = max((int(d["contributionCount"]) for d in calendar_days(calendar)),default=0)
    cells, points, months = [], [], []
    last_month = None
    for i,week in enumerate(weeks):
        days = sorted(week["contributionDays"], key=lambda d:d["weekday"])
        for day in days:
            date = dt.date.fromisoformat(day["date"])
            x,y = x0+i*step,y0+int(day["weekday"])*step
            count = int(day["contributionCount"])
            level = 0 if not count else min(4, 1+int(3*(count-1)/max(1,max_count-1)))
            cells.append((x,y,count,level,date.isoformat()))
            if date.month != last_month:
                if not months or i-months[-1][0]>=3:
                    months.append((i,date.strftime("%b")))
                last_month = date.month
        ordered = days if i%2==0 else days[::-1]
        points.extend((x0+i*step,y0+int(day["weekday"])*step) for day in ordered)
    return cells, points, months, step

def calendar_svg(calendar, animated=False):
    title = "Contribution snake" if animated else "Contribution calendar"
    subtitle = ("A little journey through a year of building" if animated else
                f'{calendar["totalContributions"]:,} contributions · rolling year')
    out = heading(title,subtitle)
    cells,points,months,step = grid(calendar)
    size = max(3, step-3)
    for i,month in months:
        out += txt(round(40+i*step,2),85,month,10,MUTED)
    for weekday,label in [(1,"M"),(3,"W"),(5,"F")]:
        out += txt(20,round(96+weekday*step+size-2,2),label,10,MUTED)
    positions = {p:i for i,p in enumerate(points)}
    duration = max(10,len(points)*0.09)
    for x,y,count,level,date in cells:
        out += f'<rect x="{x:.2f}" y="{y:.2f}" width="{size:.2f}" height="{size:.2f}" rx="2.5" fill="{LEVELS[level]}"><title>{esc(date)}: {count} contributions</title>'
        if animated and count and len(points)>1:
            t = (positions[(x,y)]+1)/(len(points)+1)
            out += f'<animate attributeName="fill" values="{LEVELS[level]};{LEVELS[0]};{LEVELS[0]}" keyTimes="0;{t:.6f};1" calcMode="discrete" dur="{duration:.2f}s" repeatCount="indefinite"/>'
        out += '</rect>'
    if animated and points:
        # Discrete, periodic grid motion; initial pose remains useful if SVG animation is disabled.
        for offset in range(min(7,len(points))-1,-1,-1):
            seq = [points[max(0,i-offset)] for i in range(len(points))]
            x,y=seq[0]
            values=";".join(f"{px:.2f} {py:.2f}" for px,py in seq)
            fill=CYAN if offset==0 else PURPLE
            out += (f'<g transform="translate({x:.2f} {y:.2f})" opacity="{1-offset*0.09:.2f}">'
                    f'<animateTransform attributeName="transform" type="translate" values="{values}" calcMode="discrete" dur="{duration:.2f}s" repeatCount="indefinite"/>'
                    f'{rect(0,0,size,size,fill,3)}')
            if offset==0:
                out += f'<circle cx="{size*.32:.2f}" cy="{size*.32:.2f}" r="1.1" fill="{BG}"/><circle cx="{size*.68:.2f}" cy="{size*.32:.2f}" r="1.1" fill="{BG}"/>'
            out += '</g>'
        out += txt(20,223,"LEARN  /  BUILD  /  SHARE  /  REPEAT",11,PURPLE,700)
    else:
        out += txt(20,223,"GitHub contribution counts",11,MUTED)
    out += txt(750,223,"Less",10,MUTED)
    for i,level in enumerate(LEVELS):
        out += rect(780+i*17,213,13,13,level,2)
    out += txt(872,223,"More",10,MUTED)
    return svg(920,240,title,out)

def render(user,repos):
    cal = user["contributionsCollection"]["contributionCalendar"]
    return dict(zip(FILES,(stats(user,repos,cal), languages(repos), calendar_svg(cal), calendar_svg(cal,True))))

def placeholders():
    result={}
    for file,title,w,h in zip(FILES,("GitHub snapshot","Language ecosystem","Contribution calendar","Contribution snake"),(450,450,920,920),(244,244,240,240)):
        content=heading(title,"READY FOR FIRST SYNC")
        content+=rect(20,90,w-40,92,PANEL,10)+txt(w/2,126,"Awaiting GitHub data",19,CYAN,700,"middle")
        content+=txt(w/2,151,"Run the profile workflow to populate this card.",12,MUTED,400,"middle")
        content+=txt(20,222,"NgoTanLoi01  /  GitHub Actions",11,PURPLE,600)
        result[file]=svg(w,h,title,content)
    return result

def write_assets(data, target):
    target.mkdir(parents=True,exist_ok=True)
    # Validate every SVG before touching existing files.
    for content in data.values():
        ET.fromstring(content)
    with tempfile.TemporaryDirectory(dir=target) as temporary:
        for name,content in data.items():
            (Path(temporary)/name).write_text(content,encoding="utf-8")
        for name in data:
            os.replace(Path(temporary)/name,target/name)

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--placeholders",action="store_true",help="Create initial cards without calling GitHub")
    parser.add_argument("--output",type=Path,default=ROOT/"assets")
    args=parser.parse_args()
    if args.placeholders:
        data=placeholders()
    else:
        token=os.environ.get("PROFILE_TOKEN")
        if not token:
            raise SystemExit("PROFILE_TOKEN is required for a live refresh.")
        user,repos=fetch(token,os.environ.get("PROFILE_LOGIN","NgoTanLoi01"))
        data=render(user,repos)
    write_assets(data,args.output)
    print(f"Validated and wrote {len(data)} SVGs.")

if __name__=="__main__":
    main()
