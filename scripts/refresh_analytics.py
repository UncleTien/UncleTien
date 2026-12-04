"""Render the public GitHub profile's analytics with Python's standard library."""

import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta
from html import escape
from html.parser import HTMLParser
from math import cos, pi, sin
import json
import os
from pathlib import Path
import re
from urllib.parse import urlencode
from urllib.request import Request, urlopen

USER = "UncleTien"
ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "assets" / "analytics"
INK = "#E2E8F0"
MUTED = "#B4C1D5"
LEVELS = ("#222D40", "#334EA3", "#587BFF", "#F85B1A", "#FFCB45")
PALETTE = ("#6B8AFF", "#FFCB45", "#F85B1A", "#91DFE6", "#AA97FF", "#8294AC")


class Calendar(HTMLParser):
    def __init__(self):
        super().__init__()
        self.cells = {}
        self.counts = {}
        self.tooltip = None
        self.label = ""

    def handle_starttag(self, tag, attrs):
        props = dict(attrs)
        if tag == "td" and {"data-date", "data-level", "id"} <= props.keys():
            self.cells[props["id"]] = (date.fromisoformat(props["data-date"]), int(props["data-level"]))
        if tag == "tool-tip" and props.get("for", "").startswith("contribution-day-"):
            self.tooltip = props["for"]
            self.label = ""

    def handle_data(self, data):
        if self.tooltip:
            self.label += data

    def handle_endtag(self, tag):
        if tag == "tool-tip" and self.tooltip:
            match = re.match(r"\s*(No|[\d,]+) contributions?\b", self.label)
            if match:
                count = match[1]
                self.counts[self.tooltip] = 0 if count == "No" else int(count.replace(",", ""))
            self.tooltip = None

    def records(self):
        if not self.cells or self.cells.keys() - self.counts.keys():
            raise ValueError("GitHub contribution calendar is missing dates or counts")
        return {day: (self.counts[cell], level) for cell, (day, level) in self.cells.items()}


def request(host, path, *, api=False):
    headers = {"User-Agent": "uncletien-profile-analytics", "Accept-Language": "en-US"}
    if api:
        headers.update({"Accept": "application/vnd.github+json", "X-GitHub-Api-Version": "2022-11-28"})
        if token := os.environ.get("GITHUB_TOKEN"):
            headers["Authorization"] = f"Bearer {token}"
    with urlopen(Request(f"https://{host}{path}", headers=headers), timeout=25) as response:
        body = response.read()
    return json.loads(body) if api else body.decode("utf-8")


def api(path):
    return request("api.github.com", path, api=True)


def repositories():
    repos = []
    page = 1
    while True:
        batch = api(f"/users/{USER}/repos?type=owner&per_page=100&page={page}")
        repos.extend(
            repo for repo in batch
            if repo["visibility"] == "public" and not repo["fork"] and repo["name"].casefold() != USER.casefold()
        )
        if len(batch) < 100:
            return repos
        page += 1


def languages_for(repo):
    return api(f"/repos/{USER}/{repo['name']}/languages")


def calendar_for(year):
    params = urlencode({"from": f"{year}-01-01", "to": f"{year}-12-31"})
    parser = Calendar()
    parser.feed(request("github.com", f"/users/{USER}/contributions?{params}"))
    return parser.records()


def calendar_window(first, today, calendars):
    days = [first + timedelta(days=index) for index in range((today - first).days + 1)]
    combined = {}
    for calendar in calendars:
        combined.update(calendar)
    missing = [day for day in days if day not in combined]
    if missing:
        raise ValueError(f"GitHub omitted {len(missing)} calendar days, starting {missing[0]}")
    values = [combined[day] for day in days]
    if any(level not in range(len(LEVELS)) or count < 0 for count, level in values):
        raise ValueError("Unexpected contribution count or intensity")
    return list(zip(days, values))


def streaks(records):
    current = longest = 0
    for _, (count, _) in records:
        current = current + 1 if count else 0
        longest = max(current, longest)

    active = records if records[-1][1][0] else records[:-1]
    current = 0
    for _, (count, _) in reversed(active):
        if not count:
            break
        current += 1
    return current, longest


def text(x, y, value, *, size=20, color=INK, weight=500, anchor="start"):
    return (
        f'<text x="{x}" y="{y}" fill="{color}" font-size="{size}" '
        f'font-weight="{weight}" text-anchor="{anchor}">{escape(str(value))}</text>'
    )


def panel(title, detail, height, children, *, style="", width=900):
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img" aria-labelledby="title desc">
<title id="title">{escape(title)}</title><desc id="desc">{escape(detail)}</desc>
{style}
<rect x="1" y="1" width="{width - 2}" height="{height - 2}" rx="19" fill="#0D1117" stroke="#34445F" stroke-width="2"/>
<path d="M29 25h31m8 0h5" stroke="#F85B1A" stroke-width="3" stroke-linecap="round"/>
<g font-family="'Avenir Next','Segoe UI',sans-serif">
{text(28, 66, title, size=31, weight=700)}
{"".join(children)}
</g>
</svg>\n"""


def stats_svg(profile, repos, records, today):
    months = Counter()
    for day, (count, _) in records:
        if count:
            months[day.replace(day=1)] += count
    total = months.total()
    top = months.most_common(5)
    slices = [(month.strftime("%b %Y"), count) for month, count in top]
    if rest := total - sum(count for _, count in top):
        slices.append(("Other months", rest))

    values = [
        text(28, 94, f"Trailing 365 days through {today.isoformat()} · {total:,} contributions",
             size=18, color=MUTED),
    ]
    cx, cy, radius = 222, 205, 88
    offset = 0
    if not slices:
        values.append(text(28, 189, "No contributions in this window", size=23, color=MUTED))
    for index, (label, count) in enumerate(slices):
        color = PALETTE[index]
        if count == total:
            shape = f'<circle cx="{cx}" cy="{cy}" r="{radius}" fill="{color}">'
        else:
            start, end = (
                2 * pi * cumulative / total - pi / 2 for cumulative in (offset, offset + count)
            )
            start_x, start_y = cx + radius * cos(start), cy + radius * sin(start)
            end_x, end_y = cx + radius * cos(end), cy + radius * sin(end)
            large_arc = int(2 * count > total)
            shape = (
                f'<path d="M{cx} {cy}L{start_x:.3f} {start_y:.3f}A{radius} {radius} 0 '
                f'{large_arc} 1 {end_x:.3f} {end_y:.3f}Z" fill="{color}" stroke="#0D1117" stroke-width="2.5">'
            )
        closing = "circle" if count == total else "path"
        share = f"{count / total:.1%}"
        values.append(f"{shape}<title>{escape(label)}: {count} contributions ({share})</title></{closing}>")
        offset += count
        y = 207 - (len(slices) - 1) * 15 + index * 30
        values.extend((
            f'<circle cx="420" cy="{y - 6}" r="6" fill="{color}"/>',
            text(442, y, label, size=21),
            text(872, y, f"{count} · {share}", size=21, weight=650, anchor="end"),
        ))

    stars = sum(repo["stargazers_count"] for repo in repos)
    star_label = "star" if stars == 1 else "stars"
    current, longest = streaks(records)
    repos_label = f"{profile['public_repos']} public repos · {stars} {star_label} on original repos"
    streak_label = f"Current streak {current}d · Longest streak {longest}d"
    values.extend((
        text(28, 325, repos_label, size=19),
        text(872, 325, streak_label, size=19, anchor="end"),
    ))
    totals = ", ".join(f"{label}: {count}" for label, count in slices) or "none"
    detail = f"Contributions by month: {totals}. {repos_label}. {streak_label}."
    return panel("Contribution breakdown by month", detail, 352, values)


def languages_svg(counts):
    total = sum(counts.values())
    if total <= 0:
        raise ValueError("GitHub returned no language byte counts")
    largest = counts.most_common(5)
    if remaining := total - sum(value for _, value in largest):
        largest.append(("Other", remaining))
    detail = "; ".join(f"{label} {count / total:.1%}" for label, count in largest)
    values = [text(28, 94, "By GitHub Linguist bytes in original public repositories", size=17, color=MUTED)]
    values.append('<defs><clipPath id="meter"><rect x="28" y="115" width="844" height="24" rx="8"/></clipPath></defs>')
    offset = 28.0
    for idx, (label, count) in enumerate(largest):
        width = 844 * count / total
        color = PALETTE[idx]
        values.append(f'<rect x="{offset:.4f}" y="115" width="{width:.4f}" height="24" fill="{color}" clip-path="url(#meter)"/>')
        offset += width
        x, y = 31 + (idx % 3) * 291, 179 + (idx // 3) * 39
        values.extend((
            f'<circle cx="{x + 6}" cy="{y - 5}" r="5" fill="{color}"/>',
            text(x + 18, y, f"{label}  {count / total:.1%}", size=19),
        ))
    return panel("Most used languages", detail, 245, values)


def activity_svg(records):
    first, last = records[0][0], records[-1][0]
    start = first - timedelta(days=first.weekday())
    total = sum(count for _, (count, _) in records)
    active = sum(count > 0 for _, (count, _) in records)
    detail = f"{total} GitHub contributions across {active} active days from {first} to {last}."
    style = """<style>
  @media (prefers-reduced-motion: no-preference) {
    .sweep { animation: cross 3.1s ease-out .2s 1 both; }
  }
  @keyframes cross { from { transform: translateX(0); opacity: 0; }
    16%, 68% { opacity: .42; } to { transform: translateX(785px); opacity: 0; } }
</style>"""
    values = [
        text(28, 94, f"{first.isoformat()} to {last.isoformat()} · {total:,} contributions · {active} active days",
             size=17, color=MUTED),
        '<defs><linearGradient id="sweep"><stop stop-color="#2454FF" stop-opacity="0"/>'
        '<stop offset=".54" stop-color="#F85B1A"/><stop offset="1" stop-color="#FFCB45" stop-opacity="0"/>'
        '</linearGradient><clipPath id="bounds"><rect x="29" y="103" width="842" height="139"/></clipPath></defs>',
    ]
    last_month_week = -10
    for day, (count, level) in records:
        week, row = divmod((day - start).days, 7)
        x, y = 32 + week * 15.65, 132 + row * 15
        values.append(f'<rect x="{x:.2f}" y="{y}" width="12" height="12" rx="2" fill="{LEVELS[level]}">'
                      f'<title>{day.isoformat()}: {count} contributions</title></rect>')
        if (day == first or day.day == 1) and week - last_month_week >= 3 and x < 845:
            values.append(text(f"{x:.2f}", 120, day.strftime("%b"), size=14, color=MUTED))
            last_month_week = week
    values.append('<g clip-path="url(#bounds)"><rect class="sweep" x="0" y="126" width="86" height="111" '
                  'fill="url(#sweep)" opacity="0"/></g>')
    values.append(text(32, 269, "Less activity", size=16, color=MUTED))
    for index, color in enumerate(LEVELS):
        values.append(f'<rect x="{140 + index * 17}" y="256" width="12" height="12" rx="2" fill="{color}"/>')
    values.append(text(234, 269, "More activity", size=16, color=MUTED))
    return panel("Contribution activity", detail, 292, values, style=style)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--as-of", type=date.fromisoformat, default=date.today())
    args = parser.parse_args()
    today = args.as_of
    first = today - timedelta(days=364)
    with ThreadPoolExecutor(max_workers=4) as pool:
        profile = pool.submit(api, f"/users/{USER}")
        repos = pool.submit(repositories).result()
        calendars = [pool.submit(calendar_for, year) for year in range(first.year, today.year + 1)]
        language_counts = Counter()
        for language in pool.map(languages_for, repos):
            language_counts.update(language)
        records = calendar_window(first, today, (calendar.result() for calendar in calendars))
        account = profile.result()
    rendered = {
        "github-stats.svg": stats_svg(account, repos, records, today),
        "languages.svg": languages_svg(language_counts),
        "contributions.svg": activity_svg(records),
    }
    OUTPUT.mkdir(parents=True, exist_ok=True)
    for filename, svg in rendered.items():
        (OUTPUT / filename).write_text(svg, encoding="utf-8")
    print(f"Rendered public GitHub analytics for {USER} through {today}: {len(records)} calendar days.")


if __name__ == "__main__":
    main()
