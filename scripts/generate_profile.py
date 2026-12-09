import json
import os
import urllib.request
from collections import Counter
from datetime import datetime, timedelta, timezone
from html import escape
from pathlib import Path

USER = "Moizzshahid"
API = "https://api.github.com"
OUT = Path("assets")
OUT.mkdir(exist_ok=True)
TOKEN = os.environ.get("GITHUB_TOKEN", "")

def api(path):
    req = urllib.request.Request(
        API + path,
        headers={
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
            "User-Agent": "profile-metrics-generator",
            **({"Authorization": f"Bearer {TOKEN}"} if TOKEN else {}),
        },
    )
    with urllib.request.urlopen(req, timeout=30) as response:
        return json.loads(response.read().decode("utf-8"))

def svg_start(width, height, title):
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">
<rect width="100%" height="100%" rx="14" fill="#0d1117"/>
<text x="28" y="34" fill="#58a6ff" font-family="monospace" font-size="13" font-weight="bold">{escape(title)}</text>
'''

def write_svg(name, body, width, height, title):
    (OUT / name).write_text(svg_start(width, height, title) + body + "\n</svg>\n", encoding="utf-8")

def text(x, y, value, size=14, color="#c9d1d9", weight="normal"):
    return f'<text x="{x}" y="{y}" fill="{color}" font-family="Arial, sans-serif" font-size="{size}" font-weight="{weight}">{escape(str(value))}</text>'

def main():
    user = api(f"/users/{USER}")
    repos = []
    for page in range(1, 4):
        batch = api(f"/users/{USER}/repos?per_page=100&sort=updated&page={page}")
        repos.extend(batch)
        if len(batch) < 100:
            break

    stars = sum(repo.get("stargazers_count", 0) for repo in repos)
    forks = sum(repo.get("forks_count", 0) for repo in repos)

    stats = ""
    metrics = [
        ("PUBLIC REPOSITORIES", len(repos)),
        ("STARS EARNED", stars),
        ("FORKS", forks),
        ("FOLLOWERS", user.get("followers", 0)),
    ]
    for i, (label, value) in enumerate(metrics):
        x = 28 + i * 218
        stats += f'<rect x="{x}" y="62" width="196" height="112" rx="10" fill="#161b22" stroke="#30363d"/>'
        stats += text(x + 16, 96, label, 10, "#8b949e", "bold")
        stats += text(x + 16, 142, f"{value:,}", 30, "#3fb950", "bold")
    stats += text(28, 210, "PUBLIC REPOSITORY DATA  /  UPDATED DAILY", 10, "#8b949e")
    write_svg("profile-stats.svg", stats, 900, 240, "MOIZ.SH  /  PROFILE METRICS")

    language_totals = Counter()
    # Analyze the 50 largest public repositories to keep the daily run efficient.
    for repo in sorted(repos, key=lambda item: item.get("size", 0), reverse=True)[:50]:
        try:
            language_totals.update(api(f"/repos/{USER}/{repo['name']}/languages"))
        except Exception:
            continue

    top_languages = language_totals.most_common(7)
    total_bytes = sum(language_totals.values()) or 1
    palette = ["#58a6ff", "#3fb950", "#d2a8ff", "#f0883e", "#f778ba", "#79c0ff", "#a5d6ff"]
    lang_body = ""
    if top_languages:
        x = 28
        bar_y = 83
        bar_width = 844
        cursor = x
        for i, (name, amount) in enumerate(top_languages):
            segment = max(2, bar_width * amount / total_bytes)
            lang_body += f'<rect x="{cursor:.1f}" y="{bar_y}" width="{segment:.1f}" height="15" rx="3" fill="{palette[i % len(palette)]}"/>'
            cursor += segment
        for i, (name, amount) in enumerate(top_languages):
            y = 132 + (i // 4) * 42
            x = 28 + (i % 4) * 218
            pct = amount * 100 / total_bytes
            lang_body += f'<circle cx="{x + 5}" cy="{y - 5}" r="5" fill="{palette[i % len(palette)]}"/>'
            lang_body += text(x + 18, y, f"{name}  {pct:.1f}%", 13)
    else:
        lang_body += text(28, 112, "Language data is not available yet.", 14)
    lang_body += text(28, 207, "LANGUAGE SHARE BY BYTES  /  TOP 50 PUBLIC REPOSITORIES", 10, "#8b949e")
    write_svg("languages.svg", lang_body, 900, 235, "CODE PROFILE  /  LANGUAGE DISTRIBUTION")

    counts = Counter()
    now = datetime.now(timezone.utc).date()
    start = now - timedelta(days=29)
    try:
        events = api(f"/users/{USER}/events/public?per_page=100")
        for event in events:
            day = datetime.fromisoformat(event["created_at"].replace("Z", "+00:00")).date()
            if start <= day <= now:
                counts[day] += 1
    except Exception:
        events = []

    activity = ""
    chart_x, chart_y, chart_w, chart_h = 36, 72, 828, 118
    activity += f'<line x1="{chart_x}" y1="{chart_y + chart_h}" x2="{chart_x + chart_w}" y2="{chart_y + chart_h}" stroke="#30363d"/>'
    max_count = max(counts.values(), default=1)
    points = []
    for i in range(30):
        day = start + timedelta(days=i)
        count = counts.get(day, 0)
        x = chart_x + i * (chart_w / 29)
        y = chart_y + chart_h - (count / max_count) * (chart_h - 12)
        points.append(f"{x:.1f},{y:.1f}")
        activity += f'<circle cx="{x:.1f}" cy="{y:.1f}" r="3" fill="#3fb950"/>'
    activity += f'<polyline points="{" ".join(points)}" fill="none" stroke="#58a6ff" stroke-width="2.5" stroke-linejoin="round"/>'
    activity += text(28, 218, f"PUBLIC EVENTS  /  LAST 30 DAYS  /  {sum(counts.values())} EVENTS IN RECENT API WINDOW", 10, "#8b949e")
    activity += text(28, 58, "Daily public GitHub events; not a complete private contribution count.", 11, "#8b949e")
    write_svg("activity.svg", activity, 900, 245, "ACTIVITY TRACE  /  RECENT PUBLIC EVENTS")

if __name__ == "__main__":
    main()
