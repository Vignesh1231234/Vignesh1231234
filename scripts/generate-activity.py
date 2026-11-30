#!/usr/bin/env python3
"""Render the public GitHub activity card shown in the profile README."""

from calendar import month_abbr
from datetime import date, timedelta
from html.parser import HTMLParser
from pathlib import Path
import re
from urllib.request import Request, urlopen

from github_stats import LOGIN, snapshot


class ContributionCalendar(HTMLParser):
    def __init__(self):
        super().__init__()
        self.days = {}
        self.counts = {}
        self.tooltip = None

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "td" and "data-date" in attrs and "data-level" in attrs:
            self.days[attrs["id"]] = (
                date.fromisoformat(attrs["data-date"]), int(attrs["data-level"])
            )
        if tag == "tool-tip" and attrs.get("for") in self.days:
            self.tooltip = attrs["for"]
            self.counts[self.tooltip] = ""

    def handle_data(self, data):
        if self.tooltip is not None:
            self.counts[self.tooltip] += data

    def handle_endtag(self, tag):
        if tag == "tool-tip":
            self.tooltip = None


def public_calendar():
    request = Request(
        f"https://github.com/users/{LOGIN}/contributions",
        headers={"User-Agent": "vignesh-profile-activity", "Accept-Language": "en"},
    )
    parser = ContributionCalendar()
    with urlopen(request, timeout=25) as response:
        parser.feed(response.read().decode())

    days = []
    for day_id, (day, level) in parser.days.items():
        match = re.match(r"\s*(No|[\d,]+) contributions? on ", parser.counts[day_id])
        if not match:
            raise ValueError(f"Missing contribution count for {day}")
        count = match[1]
        days.append((day, level, 0 if count == "No" else int(count.replace(",", ""))))
    days.sort()
    if not 365 <= len(days) <= 367 or len(days) != (days[-1][0] - days[0][0]).days + 1:
        raise ValueError("GitHub returned an incomplete public contribution calendar")
    return days


def render(days, stats):
    total = sum(count for _, _, count in days)
    metrics = (
        (total, "Contributions · 1 year"),
        (stats["repos"], "Public repositories"),
        (stats["followers"], "Followers"),
        (stats["stars"], "Stars"),
        (stats["forks"], "Forks"),
    )
    palette = ("#202b42", "#254e75", "#3268b2", "#4085df", "#70c6ff")
    svg = [
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 850 450" '
        'role="img" aria-labelledby="title description">',
        '<title id="title">GitHub statistics and contribution activity</title>',
        f'<desc id="description">{", ".join(f"{value:,} {label}" for value, label in metrics)}. '
        'A year of daily activity and totals by week for the last 12 calendar weeks.</desc>',
        """<style>
          text { font-family: system-ui, sans-serif; fill: #e9f3ff }
          .muted { fill: #aebed5; font-size: 13px }
          .heading { font-size: 18px; font-weight: 650 }
          .number { font-size: 31px; font-weight: 700 }
          .metric { animation: enter .65s ease-out both; animation-delay: var(--delay) }
          .active { animation: reveal .6s ease-out both; animation-delay: var(--delay) }
          .signal { animation: breathe 3s ease-in-out infinite }
          .scan { animation: scan 9s ease-in-out infinite }
          .bar { transform-box: fill-box; transform-origin: center bottom;
                 animation: rise .85s cubic-bezier(.2,.75,.3,1) both;
                 animation-delay: var(--delay) }
          @keyframes enter { from { opacity: .25; transform: translateY(5px) } }
          @keyframes reveal { from { opacity: .2 } to { opacity: 1 } }
          @keyframes rise { from { transform: scaleY(.04) } to { transform: scaleY(1) } }
          @keyframes breathe { 50% { opacity: .2 } }
          @keyframes scan {
            0%, 12% { opacity: 0; transform: translateX(0) }
            18%, 60% { opacity: .8 }
            68%, 100% { opacity: 0; transform: translateX(920px) }
          }
          @media (prefers-reduced-motion: reduce) {
            .active, .bar, .metric, .signal, .scan { animation: none }
          }
        </style>""",
        """<defs>
          <linearGradient id="surface" x2="1" y2="1" gradientUnits="objectBoundingBox">
            <stop stop-color="#16243c"/><stop offset="1" stop-color="#0c1423"/>
          </linearGradient>
          <linearGradient id="bar-paint" x2="0" y2="1" gradientUnits="objectBoundingBox">
            <stop stop-color="#84dbff"/><stop offset="1" stop-color="#386bd2"/>
          </linearGradient>
          <linearGradient id="beam">
            <stop stop-color="#8ee0ff" stop-opacity="0"/>
            <stop offset=".55" stop-color="#8ee0ff" stop-opacity=".26"/>
            <stop offset="1" stop-color="#8ee0ff" stop-opacity="0"/>
          </linearGradient>
          <clipPath id="calendar-window"><rect x="28" y="185" width="792" height="102"/></clipPath>
        </defs>""",
        '<rect x="1" y="1" width="848" height="448" rx="20" fill="url(#surface)" stroke="#334766"/>',
        '<text x="28" y="38" class="heading">Public GitHub activity</text>',
        '<circle cx="478" cy="33" r="9" fill="#6ce4b7" opacity=".3" class="signal"/>',
        '<circle cx="478" cy="33" r="3.5" fill="#6ce4b7"/>',
        f'<text x="822" y="38" text-anchor="end" class="muted">Auto-refresh · every 30 min · {stats["date"]} UTC</text>',
    ]
    for index, (value, label) in enumerate(metrics):
        x = 28 + index * 161
        svg.extend((
            f'<g class="metric" style="--delay:{index * .09:.2f}s">',
            f'<rect x="{x}" y="54" width="150" height="70" rx="10" fill="#1b2a43" stroke="#324561"/>',
            f'<text x="{x + 12}" y="87" class="number">{value:,}</text>',
            f'<text x="{x + 12}" y="109" class="muted">{label}</text>',
            '</g>',
        ))

    svg.append('<text x="28" y="154" class="heading">Contribution calendar</text>')
    start = days[0][0]
    sunday = start - timedelta(days=(start.weekday() + 1) % 7)
    previous_month = None
    last_label_week = -10
    for day, level, count in days:
        week, weekday = divmod((day - sunday).days, 7)
        x = 28 + week * 15
        if day.month != previous_month and week - last_label_week >= 3:
            svg.append(f'<text x="{x}" y="176" class="muted">{month_abbr[day.month]}</text>')
            previous_month = day.month
            last_label_week = week
        animation = f'class="active" style="--delay:{week * 0.022:.3f}s"' if count else ""
        svg.append(
            f'<rect x="{x}" y="{185 + weekday * 15}" width="12" height="12" rx="3" '
            f'fill="{palette[level]}" {animation}><title>{day}: {count} contributions</title></rect>'
        )

    svg.append(
        '<g clip-path="url(#calendar-window)">'
        '<rect x="-105" y="185" width="120" height="102" fill="url(#beam)" opacity="0" class="scan"/>'
        '</g>'
    )
    svg.append('<text x="28" y="317" class="heading">Weekly contributions · last 12 weeks</text>')
    svg.append('<path d="M28 355H822 M28 385H822" stroke="#334766" stroke-dasharray="3 5"/>')
    svg.append('<path d="M28 415H822" stroke="#334766"/>')
    last_week = (days[-1][0] - sunday).days // 7
    first_week = last_week - 11
    weekly = [0] * 12
    for day, _, count in days:
        index = (day - sunday).days // 7 - first_week
        if index >= 0:
            weekly[index] += count
    peak = max(1, max(weekly))
    for index, count in enumerate(weekly):
        x = 28 + index * 66
        height = round(61 * count / peak)
        label = (sunday + timedelta(weeks=first_week + index)).strftime("%b %d")
        if count:
            svg.append(
                f'<rect x="{x}" y="{414 - height}" width="50" height="{max(1, height)}" '
                f'rx="4" fill="url(#bar-paint)" class="bar" style="--delay:{index * .11:.3f}s">'
                f'<title>Week of {label}: {count} contributions</title></rect>'
            )
        svg.append(f'<text x="{x + 25}" y="{407 - height}" text-anchor="middle" class="muted">{count}</text>')
        svg.append(f'<text x="{x + 25}" y="435" text-anchor="middle" class="muted">{label}</text>')
    svg.append("</svg>")
    return "\n".join(svg) + "\n"


if __name__ == "__main__":
    days = public_calendar()
    stats = snapshot()
    asset = Path(__file__).resolve().parents[1] / "assets/profile/github-dashboard.svg"
    asset.write_text(render(days, stats), encoding="utf-8", newline="\n")
