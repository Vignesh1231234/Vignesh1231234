#!/usr/bin/env python3
"""Render the profile terminal from public GitHub REST data and a shared timeline."""
from __future__ import annotations

import argparse
from dataclasses import dataclass
from datetime import datetime, timezone
from html import escape
import json
from math import cos, pi
import os
from pathlib import Path
from urllib.request import Request, urlopen

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "assets" / "terminal"
LOGIN = "Vignesh1231234"
WIDTH, HEIGHT = 850, 408
PERIOD = 56
CELL = 10.8
FONT = "ui-monospace, SFMono-Regular, Consolas, 'Liberation Mono', monospace"
DARK = dict(black="#06090e", screen="#090e17", panel="#101926", top="#151e2b",
            line="#26384c", fg="#e5f2ff", dim="#a0b6cc", cyan="#68e9ff",
            green="#63f1b3", purple="#c4a7ff", amber="#ffc66a")
LIGHT = dict(black="#e2e9f4", screen="#f7faff", panel="#eaf1fb", top="#dbe5f2",
             line="#a6b9cf", fg="#172a42", dim="#4a627d", cyan="#00647b",
             green="#096341", purple="#6330a5", amber="#884400")
LABELS = ("BOOT", "IDENTITY", "STACK", "PROJECTS", "AI CORE", "GITHUB", "ONLINE")
NODES = ((677, 147), (748, 129), (784, 165), (668, 205), (733, 190),
         (792, 222), (690, 258), (755, 261))
EDGES = ((0, 1), (0, 3), (0, 4), (1, 2), (1, 4), (2, 4),
         (2, 5), (3, 4), (3, 6), (4, 5), (4, 6), (4, 7), (5, 7), (6, 7))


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


@dataclass(frozen=True)
class Line:
    time: float
    pieces: tuple[tuple[str, str], ...]
    typed: bool = False
    meter: bool = False

    @property
    def text(self):
        return "".join(text for _, text in self.pieces)


@dataclass(frozen=True)
class Scene:
    start: float
    end: float
    lines: tuple[Line, ...]


def output(time, text, role="fg"):
    return Line(time, ((role, text),))


def command(time, text):
    return Line(time, (("green", "$ "), ("cyan", text)), typed=True)


def entry(time, key, value, comma=True):
    return Line(time, (("dim", "  "), ("purple", f'"{key}"'), ("dim", ": "),
                       ("green", f'"{value}"'), ("dim", "," if comma else "")))


def flow(stats):
    return (
        Scene(0, 8.2, (
            Line(.38, (("cyan", "INITIALIZING NEURAL-OS..."),), typed=True),
            *(Line(at, (("fg", label), ("green", "  OK")), meter=True)
              for at, label in zip((1.85, 3.12, 4.38, 5.64), (
                  "Loading AI intelligence engine...",
                  "Loading cybersecurity modules...",
                  "Initializing developer environment...",
                  "Connecting project workspace...",
              ))),
        )),
        Scene(8.2, 17.8, (
            command(8.55, "whoami"),
            Line(9.26, (("amber", "Vignesh V"), ("dim", " / "), ("green", f"@{LOGIN}"))),
            command(10.19, "cat developer.json"),
            entry(11.24, "role", "CSE student"),
            entry(11.68, "focus", "Backend development + cybersecurity", False),
            command(12.49, "system.info"),
            output(13.37, "Bengaluru, India  /  Software engineering", "fg"),
            output(13.83, "Interests: applied AI and scalable applications", "dim"),
        )),
        Scene(17.8, 25.1, (
            command(18.15, "cat skills.json"),
            output(19.26, "{", "dim"),
            entry(19.51, "languages", "Python, JavaScript, TypeScript"),
            entry(19.92, "web", "Next.js, Tailwind CSS, HTML/CSS"),
            entry(20.33, "AI", "scikit-learn, WGAN, OpenAI API format"),
            entry(20.74, "security", "PE analysis, TLS and HTTP auditing"),
            entry(21.15, "tooling", "Git, SQLite, Jupyter, PDF.js", False),
            output(21.56, "}", "dim"),
        )),
        Scene(25.1, 35.3, (
            command(25.43, "ls ~/projects"),
            output(26.52, "01  Parallax Loom", "cyan"),
            output(26.88, "    Local-first AI decision lab", "dim"),
            output(27.50, "02  Cybersecurity Vulnerability Scanner", "green"),
            output(27.86, "    Python toolkit for authorized security audits", "dim"),
            output(28.48, "03  Malware Detection Using AI", "purple"),
            output(28.84, "    ML classifiers for executable-file features", "dim"),
            output(29.46, "04  Certificate Studio", "amber"),
            output(29.82, "    Browser-based PDF and image editing", "dim"),
        )),
        Scene(35.3, 42, (
            command(35.64, "ai.core.initialize"),
            output(36.94, "SIMULATION  /  DECORATIVE VISUALIZATION", "amber"),
            output(37.42, "Linking synthetic nodes", "fg"),
            output(37.92, "Routing illustrative pulses", "fg"),
            output(38.42, "Core visualization ready", "green"),
            output(39.10, "No operational telemetry or live services", "dim"),
        )),
        Scene(42, 50, (
            command(42.36, "github.status"),
            output(43.46, f'PUBLIC REPOSITORIES   {stats["repos"]:,}', "cyan"),
            output(43.90, f'FOLLOWERS             {stats["followers"]:,}', "green"),
            output(44.34, f'STARS ON PUBLIC REPOS {stats["stars"]:,}', "purple"),
            output(44.78, f'FORKS OF PUBLIC REPOS {stats["forks"]:,}', "amber"),
            output(45.42, f'Snapshot {stats["date"]} UTC  /  GitHub REST API', "dim"),
        )),
        Scene(50, PERIOD, (
            output(50.45, "SYSTEM ONLINE", "green"),
            output(50.97, "DEVELOPER MODE ACTIVE", "cyan"),
            output(51.48, "", "dim"),
            output(51.74, "Building the future, one commit at a time.", "fg"),
            output(52.41, "$", "green"),
        )),
    )


def timing(points, mode="linear"):
    times = ";".join(f"{time / PERIOD:.7f}" for time, _ in points)
    values = ";".join(str(value) for _, value in points)
    return (f' dur="{PERIOD}s" repeatCount="indefinite" calcMode="{mode}"'
            f' keyTimes="{times}" values="{values}"')


def animate(attribute, points, mode="linear"):
    return f'<animate attributeName="{attribute}"{timing(points, mode)}/>'


def gate(start, end):
    points = [(0, 0)]
    if start:
        points.append((start, 0))
    points += [(start + .25, 1), (end - .35, 1), (end, 0)]
    if end < PERIOD:
        points.append((PERIOD, 0))
    return animate("opacity", points)


def reveal(line):
    return animate("opacity", [(0, 0), (line.time, 0), (line.time + .24, 1), (PERIOD, 1)])


def typing(line):
    points = [(0, 0)]
    for n in range(1, len(line.text) + 1):
        points.append((line.time + (n - 1) * .045, n * CELL + 1))
    points.append((PERIOD, points[-1][1]))
    return animate("width", points, "discrete")


def text(x, y, words, color, size=18, extra=""):
    return f'<text x="{x}" y="{y}" font-size="{size}" fill="{color}" {extra}>{escape(words)}</text>'


def tokens(line, y, colors):
    pieces = "".join(f'<tspan fill="{colors[role]}">{escape(value)}</tspan>' for role, value in line.pieces)
    # Fixed glyph advance lets the clipping rectangle advance one character at a time.
    length = max(CELL, len(line.text) * CELL)
    return (f'<text x="43" y="{y}" font-size="18" textLength="{length:.1f}" '
            f'lengthAdjust="spacingAndGlyphs" xml:space="preserve">{pieces}</text>')


def scene_svg(scene, index, p):
    parts = [f'<g opacity="0">{gate(scene.start, scene.end)}']
    for row, line in enumerate(scene.lines):
        y = 136 + row * 24
        if line.typed:
            key = f"type-{index}-{row}"
            parts.append(f'<clipPath id="{key}"><rect x="43" y="{y - 19}" width="0" height="25">'
                         f'{typing(line)}</rect></clipPath><g clip-path="url(#{key})">{tokens(line, y, p)}</g>')
            finish = line.time + len(line.text) * .045 + .18
            movement = [(0, 43)] + [(line.time + n * .045, round(43 + n * CELL, 1))
                                     for n in range(len(line.text) + 1)]
            movement.append((PERIOD, movement[-1][1]))
            visibility = [(0, 0), (line.time, 1), (finish, 0), (PERIOD, 0)]
            parts.append(f'<rect x="43" y="{y - 14}" width="9" height="16" rx="2" fill="{p["green"]}" opacity="0">'
                         f'{animate("x", movement, "discrete")}{animate("opacity", visibility, "discrete")}</rect>')
        elif line.meter:
            y = 147 + (row - 1) * 43 + 25
            parts.append(f'<g opacity="0">{reveal(line)}{text(43, y, line.pieces[0][1], p["fg"])}'
                         f'<rect x="43" y="{y + 9}" width="390" height="4" rx="2" fill="{p["line"]}"/>'
                         f'<rect x="43" y="{y + 9}" width="0" height="4" rx="2" fill="{p["cyan"]}">'
                         f'{animate("width", [(0, 0), (line.time, 0), (line.time + .77, 390), (PERIOD, 390)])}</rect>'
                         f'<g opacity="0">{reveal(output(line.time + .79, ""))}{text(454, y + 9, "OK", p["green"], 15)}</g></g>')
        else:
            parts.append(f'<g opacity="0">{reveal(line)}{tokens(line, y, p)}</g>')
    if index == 6:
        parts.append(f'<g opacity="0">{reveal(output(52.41, ""))}'
                     f'<rect x="63" y="219" width="10" height="19" rx="2" fill="{p["green"]}">'
                     '<animate attributeName="opacity" values="1;.2;1" dur="1.15s" repeatCount="indefinite"/></rect></g>')
    return "".join(parts) + "</g>"


def shell_svg(p):
    return f'''
    <rect x="7" y="12" width="836" height="390" rx="23" fill="{p["black"]}" opacity=".75"/>
    <rect x="8" y="7" width="834" height="390" rx="22" fill="url(#glass)" stroke="url(#edge)" stroke-width="2"/>
    <rect x="14" y="13" width="822" height="378" rx="17" fill="{p["screen"]}" stroke="{p["line"]}"/>
    <path d="M14 54V31Q14 13 31 13H819Q836 13 836 31V54Z" fill="{p["top"]}"/>
    <path d="M14 54H836M30 100H820M609 114V353M30 359H820" stroke="{p["line"]}"/>
    <circle cx="38" cy="34" r="5" fill="#ff787c"/><circle cx="55" cy="34" r="5" fill="#ffcb65"/>
    <circle cx="72" cy="34" r="5" fill="#68dca3"/>
    {text(94, 40, "NEURAL-OS", p["fg"], 18, 'font-weight="700"')}
    {text(812, 39, "VIRTUAL TERMINAL", p["dim"], 12, 'text-anchor="end" letter-spacing="1.2"')}
    <rect x="630" y="115" width="182" height="218" rx="13" fill="{p["panel"]}" stroke="{p["line"]}"/>
    {text(647, 299, "NEURAL MODEL", p["fg"], 14, 'font-weight="700"')}
    {text(647, 318, "SIMULATION ONLY", p["amber"], 12)}
    {text(43, 383, "VIGNESH V", p["fg"], 13, 'font-weight="700"')}
    {text(808, 383, "SIMULATED TERMINAL  /  PUBLIC GITHUB DATA", p["dim"], 12, 'text-anchor="end"')}
    '''


def side_svg(p, floating):
    parts = []
    for i, (a, b) in enumerate(EDGES):
        x, y = NODES[a]
        u, v = NODES[b]
        parts.append(f'<path d="M{x} {y}L{u} {v}" stroke="{p["purple"]}" opacity=".37"/>')
        if floating:
            accent = p["cyan"] if i % 2 else p["green"]
            parts.append(f'<circle r="2.5" fill="{accent}" opacity=".80"><animateMotion '
                         f'path="M{x} {y}L{u} {v}" dur="{2.1 + (i % 5) * .33:.2f}s" '
                         f'begin="-{i * .23:.2f}s" repeatCount="indefinite"/></circle>')
    for i, (x, y) in enumerate(NODES):
        color = p["cyan"] if i % 2 else p["green"]
        radius = 9 if i == 4 else 5
        parts.append(f'<circle cx="{x}" cy="{y}" r="{radius + 5}" fill="{color}" opacity=".12"/>'
                     f'<circle cx="{x}" cy="{y}" r="{radius}" fill="{p["panel"]}" stroke="{color}"/>'
                     f'<circle cx="{x}" cy="{y}" r="{radius / 2}" fill="{color}"/>')
    if floating:
        parts.append('<g opacity="0">' + gate(35.3, 42)
                     + f'<circle cx="733" cy="190" r="19" fill="none" stroke="{p["cyan"]}">'
                     '<animate attributeName="r" values="12;33" dur="1.7s" repeatCount="indefinite"/>'
                     '<animate attributeName="opacity" values=".85;0" dur="1.7s" repeatCount="indefinite"/></circle></g>')
    return "".join(parts)


def svg(p, scenes, stats, static=False):
    animated_edge = "" if static else ('<animateTransform attributeName="gradientTransform" type="rotate" '
                                       'from="0 .5 .5" to="360 .5 .5" dur="17s" repeatCount="indefinite"/>')
    description = (f"Vignesh V, GitHub {LOGIN}, studies computer science and focuses on backend "
                   "development, cybersecurity, and applied AI. The interface simulates a boot sequence. "
                   f'GitHub public snapshot for {stats["date"]} UTC: {stats["repos"]} public repositories, '
                   f'{stats["followers"]} followers, {stats["stars"]} stars across owned public repositories, '
                   f'and {stats["forks"]} forks across owned public repositories.')
    parts = [f'''<svg xmlns="http://www.w3.org/2000/svg" width="{WIDTH}" height="{HEIGHT}" viewBox="0 0 {WIDTH} {HEIGHT}"
role="img" aria-labelledby="terminal-title terminal-desc" font-family="{FONT}">
<title id="terminal-title">Neural-OS developer terminal for Vignesh V</title>
<desc id="terminal-desc">{escape(description)}</desc>
<defs>
  <linearGradient id="edge"><stop stop-color="{p["cyan"]}"/><stop offset=".33" stop-color="{p["line"]}"/>
  <stop offset=".62" stop-color="{p["purple"]}"/><stop offset="1" stop-color="{p["green"]}"/>{animated_edge}</linearGradient>
  <linearGradient id="glass" x2="0" y2="1"><stop stop-color="{p["top"]}"/><stop offset="1" stop-color="{p["black"]}"/></linearGradient>
  <pattern id="scan" width="4" height="5" patternUnits="userSpaceOnUse"><path d="M0 4.5H4" stroke="{p["fg"]}" opacity=".032"/></pattern>
</defs>
{shell_svg(p)}
<rect x="31" y="108" width="570" height="243" rx="8" fill="url(#scan)"/>
{side_svg(p, not static)}
''']
    if static:
        parts.append(text(43, 83, "PROFILE SUMMARY", p["cyan"], 16, 'font-weight="700"'))
        summary = (
            ("green", f"Vignesh V  /  @{LOGIN}"),
            ("fg", "CSE student · Backend · Cybersecurity · Applied AI"),
            ("dim", "Python · JS/TS · Next.js · scikit-learn · SQLite"),
            ("cyan", "Parallax Loom · Certificate Studio"),
            ("purple", "Security Scanner · Malware Detection Using AI"),
            ("cyan", f'{stats["repos"]:,} public repos  /  {stats["followers"]:,} followers'),
            ("amber", f'{stats["stars"]:,} repo stars  /  {stats["forks"]:,} repo forks'),
            ("dim", f'GitHub REST snapshot · {stats["date"]} UTC'),
        )
        for i, (role, wording) in enumerate(summary):
            parts.append(text(43, 137 + i * 27, wording, p[role], 17))
    else:
        for i, scene in enumerate(scenes):
            x = 43 + i * 111
            parts.append(text(x, 83, LABELS[i], p["dim"], 13))
            parts.append(f'<g opacity="0">{gate(scene.start, scene.end)}'
                         f'{text(x, 83, LABELS[i], p["cyan"], 13, "font-weight=\"700\"")}'
                         f'<rect x="{x}" y="91" width="77" height="2" rx="1" fill="{p["cyan"]}"/></g>')
            parts.append(scene_svg(scene, i, p))
        parts.append(f'<circle cx="791" cy="297" r="4" fill="{p["green"]}">'
                     '<animate attributeName="opacity" values=".32;.95;.32" dur="2.8s" repeatCount="indefinite"/></circle>')
        for i in range(8):
            x, y = 637 + (i * 47 % 163), 127 + (i * 71 % 148)
            parts.append(f'<circle r="1" opacity=".37" fill="{p["cyan"]}"><animateMotion '
                         f'path="M{x} {y}l12 -17" dur="{5 + i * .4:.1f}s" '
                         f'begin="-{i * .34:.2f}s" repeatCount="indefinite"/></circle>')
    return "".join(parts) + "</svg>\n"


def mono(size):
    for candidate in ("DejaVuSansMono.ttf", "consola.ttf",
                      "C:/Windows/Fonts/consola.ttf",
                      "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"):
        try:
            return ImageFont.truetype(candidate, size)
        except OSError:
            continue
    raise RuntimeError("A monospace font (DejaVu Sans Mono or Consolas) is required.")


def gif(path, scenes):
    # Render into one stable, compact palette; Pillow stores unchanged areas as deltas.
    scale = .80
    normal, small = mono(14), mono(10)
    p = DARK
    palette = list(dict.fromkeys(p.values())) + ["#ff787c", "#ffcb65", "#68dca3"]
    rgb = [tuple(bytes.fromhex(color[1:])) for color in palette]
    # Intermediate ramps retain antialiased text in the indexed GIF palette.
    bg = tuple(bytes.fromhex(p["screen"][1:]))
    rgb += [tuple(round(start + (end - start) * step / 5) for start, end in zip(bg, color))
            for color in rgb[1:] for step in range(1, 5)]
    color_table = Image.new("P", (1, 1))
    color_table.putpalette([channel for color in rgb for channel in color] + [0] * (768 - len(rgb) * 3))

    def scaled(*values):
        return tuple(round(n * scale) for n in values)

    def frame(t):
        image = Image.new("RGB", scaled(WIDTH, HEIGHT), p["black"])
        d = ImageDraw.Draw(image)
        d.rounded_rectangle(scaled(8, 7, 842, 397), 15, fill=p["screen"], outline=p["cyan"], width=1)
        d.rounded_rectangle(scaled(15, 14, 835, 53), 9, fill=p["top"])
        for i, c in enumerate(palette[-3:]):
            x = 38 + i * 17
            d.ellipse(scaled(x - 5, 29, x + 5, 39), fill=c)
        d.text(scaled(94, 23), "NEURAL-OS", fill=p["fg"], font=normal)
        d.text(scaled(683, 27), "VIRTUAL TERMINAL", fill=p["dim"], font=small)
        d.rounded_rectangle(scaled(630, 115, 812, 333), 10, fill=p["panel"], outline=p["line"])
        for i, (a, b) in enumerate(EDGES):
            (x, y), (u, v) = NODES[a], NODES[b]
            d.line(scaled(x, y, u, v), fill=p["line"])
            phase = (t / (2.1 + (i % 5) * .33) + i * .16) % 1
            xx, yy = x + (u - x) * phase, y + (v - y) * phase
            d.ellipse(scaled(xx - 2, yy - 2, xx + 2, yy + 2), fill=p["green" if i % 2 else "cyan"])
        for i, (x, y) in enumerate(NODES):
            r = 7 if i == 4 else 4
            d.ellipse(scaled(x-r, y-r, x+r, y+r), fill=p["panel"], outline=p["cyan"])
        d.text(scaled(647, 283), "NEURAL MODEL", fill=p["fg"], font=small)
        d.text(scaled(647, 305), "SIMULATION ONLY", fill=p["amber"], font=small)
        d.line(scaled(30, 100, 820, 100), fill=p["line"])
        d.line(scaled(30, 359, 820, 359), fill=p["line"])
        d.text(scaled(43, 372), "VIGNESH V", fill=p["fg"], font=small)
        d.text(scaled(491, 372), "SIMULATED TERMINAL / PUBLIC GITHUB DATA", fill=p["dim"], font=small)
        index, scene = next((i, s) for i, s in enumerate(scenes) if s.start <= t < s.end)
        for i, label in enumerate(LABELS):
            d.text(scaled(43 + i * 111, 72), label, fill=p["cyan" if index == i else "dim"], font=small)
        for row, line in enumerate(scene.lines):
            if t < line.time or t >= scene.end - .24:
                continue
            if line.meter:
                y = 172 + (row - 1) * 43
                d.text(scaled(43, y - 18), line.pieces[0][1], fill=p["fg"], font=normal)
                d.rectangle(scaled(43, y+9, 433, y+12), fill=p["line"])
                d.rectangle(scaled(43, y+9, 43 + 390 * min(1, (t-line.time)/.77), y+12), fill=p["cyan"])
                if t >= line.time + .79:
                    d.text(scaled(454, y - 5), "OK", fill=p["green"], font=small)
                continue
            limit = 1 + int((t - line.time) / .045) if line.typed else len(line.text)
            x, y = scaled(43, 119 + row * 24)
            for role, wording in line.pieces:
                visible = wording[:max(0, limit)]
                d.text((x, y), visible, fill=p[role], font=normal)
                x += normal.getlength(visible)
                limit -= len(visible)
        if index == 4:
            ring = 13 + 13 * ((t / 1.7) % 1)
            d.ellipse(scaled(733-ring, 190-ring, 733+ring, 190+ring), outline=p["cyan"])
        if index == 6 and t >= 52.41 and cos(t * 2 * pi / 1.15) > -.25:
            d.rectangle(scaled(63, 219, 73, 238), fill=p["green"])
        return image.quantize(palette=color_table, dither=Image.Dither.NONE)

    frames = [frame(n / 6) for n in range(PERIOD * 6)]
    # GIF delays have 10 ms resolution. Distribute rounding to preserve the period.
    durations = [170 if i % 3 != 2 else 160 for i in range(len(frames))]
    frames[0].save(path, save_all=True, append_images=frames[1:], duration=durations,
                   loop=0, optimize=True, disposal=1)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ASSETS)
    args = parser.parse_args()
    stats = snapshot()
    scenes = flow(stats)
    args.output.mkdir(parents=True, exist_ok=True)
    for name, palette, still in (
        ("developer-terminal.svg", DARK, False),
        ("developer-terminal-light.svg", LIGHT, False),
        ("developer-terminal-static.svg", DARK, True),
    ):
        (args.output / name).write_text(svg(palette, scenes, stats, static=still), encoding="utf-8", newline="\n")
    gif(args.output / "developer-terminal.gif", scenes)
    print(f"Rendered terminal from public GitHub REST data ({stats['date']} UTC).")


if __name__ == "__main__":
    main()

