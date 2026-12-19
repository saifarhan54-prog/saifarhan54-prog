#!/usr/bin/env python3
"""
Auto-updates the GitHub Profile README with:
  1. Live Formula 1 2027 Next-Race Countdown (Animated Pit-Wall SVG)
  2. Latest 5 public GitHub activities / commits for saifarhan54-prog
Uses Python stdlib only — zero external dependencies required.
"""

from __future__ import annotations

import datetime as dt
import html
import json
import os
import re
import urllib.error
import urllib.request
from pathlib import Path

USERNAME = os.environ.get("GITHUB_USERNAME", "saifarhan54-prog")
TOKEN = os.environ.get("GITHUB_TOKEN", "")
README_PATH = Path("README.md")
F1_SVG_PATH = Path("assets/f1-telemetry.svg")

# Official 2027 FIA Formula One World Championship Calendar (Race Dates in UTC)
F1_2027_CALENDAR = [
    {"round": 0,  "name": "Bahrain Pre-Season Testing", "circuit": "Bahrain International Circuit", "location": "Sakhir, Bahrain", "date": "2027-02-24", "sprint": False, "is_test": True},
    {"round": 1,  "name": "Bahrain Grand Prix",         "circuit": "Bahrain International Circuit", "location": "Sakhir, Bahrain", "date": "2027-03-14", "sprint": True},
    {"round": 2,  "name": "Saudi Arabian Grand Prix",   "circuit": "Jeddah Corniche Circuit",       "location": "Jeddah, Saudi Arabia", "date": "2027-03-21", "sprint": False},
    {"round": 3,  "name": "Australian Grand Prix",      "circuit": "Albert Park Circuit",           "location": "Melbourne, Australia", "date": "2027-04-04", "sprint": True},
    {"round": 4,  "name": "Japanese Grand Prix",        "circuit": "Suzuka Circuit",                "location": "Suzuka, Japan", "date": "2027-04-11", "sprint": True},
    {"round": 5,  "name": "Chinese Grand Prix",         "circuit": "Shanghai International Circuit","location": "Shanghai, China", "date": "2027-04-18", "sprint": False},
    {"round": 6,  "name": "Miami Grand Prix",           "circuit": "Miami International Autodrome", "location": "Miami, USA", "date": "2027-05-02", "sprint": False},
    {"round": 7,  "name": "Canadian Grand Prix",        "circuit": "Circuit Gilles-Villeneuve",     "location": "Montreal, Canada", "date": "2027-05-23", "sprint": True},
    {"round": 8,  "name": "Monaco Grand Prix",          "circuit": "Circuit de Monaco",             "location": "Monte Carlo, Monaco", "date": "2027-06-06", "sprint": True},
    {"round": 9,  "name": "Portuguese Grand Prix",      "circuit": "Algarve International Circuit", "location": "Portimao, Portugal", "date": "2027-06-20", "sprint": False},
    {"round": 10, "name": "British Grand Prix",         "circuit": "Silverstone Circuit",           "location": "Silverstone, UK", "date": "2027-07-04", "sprint": True},
    {"round": 11, "name": "Austrian Grand Prix",        "circuit": "Red Bull Ring",                 "location": "Spielberg, Austria", "date": "2027-07-11", "sprint": False},
    {"round": 12, "name": "Belgian Grand Prix",         "circuit": "Spa-Francorchamps",             "location": "Spa, Belgium", "date": "2027-07-25", "sprint": False},
    {"round": 13, "name": "Hungarian Grand Prix",       "circuit": "Hungaroring",                   "location": "Budapest, Hungary", "date": "2027-08-01", "sprint": False},
    {"round": 14, "name": "Italian Grand Prix",         "circuit": "Autodromo Nazionale Monza",     "location": "Monza, Italy", "date": "2027-09-05", "sprint": True},
    {"round": 15, "name": "Spanish Grand Prix",         "circuit": "Madring Circuit",               "location": "Madrid, Spain", "date": "2027-09-12", "sprint": False},
    {"round": 16, "name": "Azerbaijan Grand Prix",      "circuit": "Baku City Circuit",             "location": "Baku, Azerbaijan", "date": "2027-09-26", "sprint": False},
    {"round": 17, "name": "Turkish Grand Prix",         "circuit": "Istanbul Park",                 "location": "Istanbul, Turkiye", "date": "2027-10-03", "sprint": False},
    {"round": 18, "name": "Singapore Grand Prix",       "circuit": "Marina Bay Street Circuit",     "location": "Marina Bay, Singapore", "date": "2027-10-10", "sprint": False},
    {"round": 19, "name": "United States Grand Prix",   "circuit": "Circuit of The Americas",       "location": "Austin, USA", "date": "2027-10-24", "sprint": False},
    {"round": 20, "name": "Mexico City Grand Prix",     "circuit": "Autodromo Hermanos Rodriguez",  "location": "Mexico City, Mexico", "date": "2027-10-31", "sprint": False},
    {"round": 21, "name": "Sao Paulo Grand Prix",       "circuit": "Interlagos Circuit",            "location": "Sao Paulo, Brazil", "date": "2027-11-07", "sprint": True},
    {"round": 22, "name": "Las Vegas Grand Prix",       "circuit": "Las Vegas Strip Circuit",       "location": "Las Vegas, USA", "date": "2027-11-20", "sprint": False},
    {"round": 23, "name": "Qatar Grand Prix",           "circuit": "Lusail International Circuit",  "location": "Lusail, Qatar", "date": "2027-12-05", "sprint": True},
    {"round": 24, "name": "Abu Dhabi Grand Prix",       "circuit": "Yas Marina Circuit",            "location": "Abu Dhabi, UAE", "date": "2027-12-12", "sprint": True},
]


def get_next_f1_event(today: dt.date) -> tuple[dict, int, dict | None]:
    next_event = None
    next_gp = None
    for ev in F1_2027_CALENDAR:
        ev_date = dt.date.fromisoformat(ev["date"])
        if ev_date >= today:
            if next_event is None:
                next_event = ev
            if not ev.get("is_test") and next_gp is None:
                next_gp = ev
                break
    if next_event is None:
        next_event = F1_2027_CALENDAR[-1]
        return next_event, 0, next_event
    days_left = (dt.date.fromisoformat(next_event["date"]) - today).days
    return next_event, days_left, next_gp


def render_f1_svg(event: dict, days_left: int, next_gp: dict | None, today: dt.date) -> str:
    round_num = event["round"]
    total_rounds = 24
    pct = max(4, int((round_num / total_rounds) * 100)) if round_num > 0 else 4
    bar_width = int(420 * (pct / 100))

    if event.get("is_test"):
        round_label = "2027 PRE-SEASON TEST"
        status_sub = (
            f"ROUND 01 BAHRAIN GP IN {(dt.date.fromisoformat(next_gp['date']) - today).days} DAYS"
            if next_gp
            else "SEASON LIGHTS OUT SOON"
        )
    else:
        round_label = f"ROUND {round_num:02d} / {total_rounds}"
        status_sub = "SPRINT WEEKEND" if event.get("sprint") else "GRAND PRIX WEEKEND"

    ev_name = html.escape(event["name"].upper())
    ev_loc = html.escape(f"{event['circuit']} // {event['location']}".upper())
    ev_date_fmt = dt.date.fromisoformat(event["date"]).strftime("%d %b %Y").upper()
    countdown_text = "RACE DAY!" if days_left == 0 else f"T-{days_left:02d} DAYS"

    return f"""<svg width="900" height="145" viewBox="0 0 900 145" fill="none" xmlns="http://www.w3.org/2000/svg">
  <defs>
    <linearGradient id="f1Bg" x1="0" y1="0" x2="900" y2="145" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="#080A0F"/>
      <stop offset="65%" stop-color="#110B10"/>
      <stop offset="100%" stop-color="#1B0A11"/>
    </linearGradient>
    <linearGradient id="f1Red" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0%" stop-color="#FF1E3C"/>
      <stop offset="100%" stop-color="#FF6B4A"/>
    </linearGradient>
    <clipPath id="f1Clip"><rect width="900" height="145" rx="14"/></clipPath>
  </defs>
  <style>
    .mono {{ font-family: 'JetBrains Mono', Consolas, Menlo, monospace; letter-spacing: 1.5px; }}
    .race {{ font-family: 'Segoe UI', -apple-system, Roboto, Arial, sans-serif; font-weight: 800; font-size: 26px; fill: #F8FAFC; letter-spacing: 1.5px; }}
    .count {{ font-family: 'JetBrains Mono', Consolas, Menlo, monospace; font-weight: 800; font-size: 30px; fill: #FF2E4C; }}
    .l1 {{ animation: lights 3.5s ease-in-out infinite; }}
    .l2 {{ animation: lights 3.5s ease-in-out 0.35s infinite; }}
    .l3 {{ animation: lights 3.5s ease-in-out 0.70s infinite; }}
    .l4 {{ animation: lights 3.5s ease-in-out 1.05s infinite; }}
    .l5 {{ animation: lights 3.5s ease-in-out 1.40s infinite; }}
    @keyframes lights {{
      0%, 15% {{ opacity: 0.2; }}
      35%, 75% {{ opacity: 1; }}
      85%, 100% {{ opacity: 0.15; }}
    }}
  </style>
  <g clip-path="url(#f1Clip)">
    <rect width="900" height="145" fill="url(#f1Bg)"/>
    <rect x="0" y="0" width="6" height="145" fill="url(#f1Red)"/>

    <g transform="translate(32, 22)">
      <rect x="0" y="0" width="94" height="20" rx="10" fill="#171B26" stroke="#283044"/>
      <circle class="l1" cx="15" cy="10" r="4" fill="#FF1E3C"/>
      <circle class="l2" cx="31" cy="10" r="4" fill="#FF1E3C"/>
      <circle class="l3" cx="47" cy="10" r="4" fill="#FF1E3C"/>
      <circle class="l4" cx="63" cy="10" r="4" fill="#FF1E3C"/>
      <circle class="l5" cx="79" cy="10" r="4" fill="#FF1E3C"/>
      <text x="108" y="14" class="mono" font-size="11" fill="#CBD5E1">F1 PIT-WALL // {round_label} // {status_sub}</text>
    </g>

    <text x="32" y="78" class="race">{ev_name}</text>
    <text x="32" y="100" class="mono" font-size="11" fill="#94A3B8">{ev_loc}</text>

    <rect x="32" y="116" width="420" height="6" rx="3" fill="#1E2433"/>
    <rect x="32" y="116" width="{bar_width}" height="6" rx="3" fill="url(#f1Red)"/>
    <text x="464" y="122" class="mono" font-size="10" fill="#64748B">SEASON PROGRESS: {round_num:02d}/24</text>

    <rect x="652" y="24" width="220" height="96" rx="12" fill="#121520" stroke="#2A1D27"/>
    <text x="762" y="50" text-anchor="middle" class="mono" font-size="10" fill="#94A3B8">NEXT SESSION // {ev_date_fmt}</text>
    <text x="762" y="88" text-anchor="middle" class="count">{countdown_text}</text>
    <text x="762" y="108" text-anchor="middle" class="mono" font-size="9" fill="#64748B">AUTO-SYNCED {today.isoformat()}</text>

    <rect x="0.5" y="0.5" width="899" height="144" rx="13.5" stroke="#242938"/>
  </g>
</svg>
"""


def fetch_recent_activity(username: str, limit: int = 5) -> list[str]:
    url = f"https://api.github.com/users/{username}/events/public?per_page=30"
    headers = {"Accept": "application/vnd.github+json", "User-Agent": "saifarhan54-prog-telemetry"}
    if TOKEN:
        headers["Authorization"] = f"Bearer {TOKEN}"
    try:
        req = urllib.request.Request(url, headers=headers)
        with urllib.request.urlopen(req, timeout=12) as resp:
            events = json.loads(resp.read().decode("utf-8"))
    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError):
        return []

    lines: list[str] = []
    for ev in events:
        etype = ev.get("type", "")
        repo = ev.get("repo", {}).get("name", "")
        created = ev.get("created_at", "")[:10]
        repo_link = f"[`{repo}`](https://github.com/{repo})"

        if etype == "PushEvent":
            commits = ev.get("payload", {}).get("commits", [])
            if commits:
                msg = commits[-1].get("message", "").splitlines()[0][:65]
                sha = commits[-1].get("sha", "")[:7]
                lines.append(f"- `{created}` **PUSH** `{sha}` to {repo_link} — _{msg}_")
            else:
                lines.append(f"- `{created}` **PUSH** updated {repo_link}")
        elif etype == "CreateEvent":
            ref_type = ev.get("payload", {}).get("ref_type", "branch")
            lines.append(f"- `{created}` **INIT** created {ref_type} in {repo_link}")
        elif etype == "PullRequestEvent":
            action = ev.get("payload", {}).get("action", "updated")
            pr = ev.get("payload", {}).get("pull_request", {})
            title = pr.get("title", "Pull Request")[:60]
            lines.append(f"- `{created}` **PR** {action} in {repo_link} — _{title}_")
        elif etype == "WatchEvent":
            lines.append(f"- `{created}` **STAR** starred {repo_link}")
        elif etype == "IssuesEvent":
            action = ev.get("payload", {}).get("action", "updated")
            title = ev.get("payload", {}).get("issue", {}).get("title", "")[:55]
            if not title.startswith("ttt:"):
                lines.append(f"- `{created}` **ISSUE** {action} in {repo_link} — _{title}_")
        if len(lines) >= limit:
            break
    return lines


def replace_section(content: str, start_marker: str, end_marker: str, body: str) -> str:
    pattern = re.compile(
        rf"({re.escape(start_marker)})(.*?)({re.escape(end_marker)})",
        re.DOTALL,
    )
    return pattern.sub(lambda m: f"{m.group(1)}\n{body}\n{m.group(3)}", content)


def main() -> None:
    today = dt.datetime.now(dt.timezone.utc).date()
    event, days_left, next_gp = get_next_f1_event(today)

    F1_SVG_PATH.parent.mkdir(parents=True, exist_ok=True)
    F1_SVG_PATH.write_text(render_f1_svg(event, days_left, next_gp, today), encoding="utf-8")

    activity = fetch_recent_activity(USERNAME, limit=5)
    if not activity:
        activity = [
            f"- `{today.isoformat()}` **ONLINE** Telemetry engine synced — latest commits auto-populate on every daily Action run.",
            f"- **Featured Build** [`{USERNAME}/CIVIS`](https://github.com/{USERNAME}/CIVIS) — Real-time CCTV computer vision backend",
        ]

    readme = README_PATH.read_text(encoding="utf-8")
    f1_block = (
        '<div align="center">\n'
        '  <img src="./assets/f1-telemetry.svg" width="100%" alt="Formula 1 Live Telemetry Countdown" />\n'
        "</div>"
    )
    readme = replace_section(readme, "<!-- F1-START -->", "<!-- F1-END -->", f1_block)
    readme = replace_section(readme, "<!-- ACTIVITY-START -->", "<!-- ACTIVITY-END -->", "\n".join(activity))
    README_PATH.write_text(readme, encoding="utf-8")
    print(f"Updated F1 telemetry ({event['name']}, T-{days_left}d) & {len(activity)} activity items.")


if __name__ == "__main__":
    main()
