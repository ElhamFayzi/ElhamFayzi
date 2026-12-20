"""Render a GitHub contribution calendar as a 3D skyline SVG."""
import argparse
from calendar import month_abbr
import json
import math
import os
from dataclasses import dataclass
from datetime import date, timedelta
from pathlib import Path
from random import Random
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen
from xml.etree.ElementTree import Element, SubElement, tostring

from profile_theme import light_styles, load_config, write_theme_pair

QUERY = """
query CommitCity($login: String!) {
  user(login: $login) {
    contributionsCollection {
      contributionCalendar {
        weeks { contributionDays { date contributionCount } }
      }
    }
  }
}
"""
CITY_CONFIG = load_config()
CITY = CITY_CONFIG["city_palette"]
CITY_LIGHT = CITY_CONFIG["city_light_palette"]
# Background, text, empty tile, roof, and two visible wall colors.
THEMES = {
    "midnight": tuple(CITY[key] for key in ("background", "ink", "ground", "roof", "right", "left")),
    "daylight": ("#f4f8fc", "#172b46", "#dbe6f1", "#3794fc", "#2464bb", "#194d92"),
    "sunset": ("#211327", "#ffe8dc", "#432640", "#ffae83", "#bd5476", "#853e67"),
}
TILE = 0.82
NIGHT_ROOFS = tuple(CITY[key] for key in ("roof_low", "roof_medium", "roof"))
# The week axis slopes down about 10° and the weekday axis about 34°.
WEEK_STEP = (21, 3.9)
WEEKDAY_STEP = (-18, 12)


@dataclass(frozen=True)
class Day:
    date: date
    count: int


def fetch(login, token):
    request = Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": {"login": login}}).encode(),
        headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json",
                 "User-Agent": "CommitCity"},
    )
    try:
        with urlopen(request, timeout=30) as response:
            return json.load(response)
    except HTTPError as exc:
        raise ValueError(f"GitHub returned HTTP {exc.code}. Check token access and rate limits.") from None
    except (URLError, TimeoutError):
        raise ValueError("Could not reach GitHub GraphQL.") from None


def parse_calendar(payload):
    if isinstance(payload, dict) and payload.get("errors"):
        raise ValueError("GitHub GraphQL rejected the query. Check the login and token access.")
    try:
        user = payload["data"]["user"]
        if user is None:
            raise ValueError("GitHub user was not found.")
        weeks = user["contributionsCollection"]["contributionCalendar"]["weeks"]
        days = []
        for week in weeks:
            for entry in week["contributionDays"]:
                count = entry["contributionCount"]
                if type(count) is not int or count < 0:
                    raise ValueError("Contribution counts must be nonnegative integers.")
                days.append(Day(date.fromisoformat(entry["date"]), count))
    except (KeyError, TypeError):
        raise ValueError("Expected a GitHub GraphQL contribution calendar.") from None
    if not days or len({day.date for day in days}) != len(days):
        raise ValueError("The calendar must contain unique contribution dates.")
    return sorted(days, key=lambda day: day.date)


def project(x, y, height=0):
    return (x * WEEK_STEP[0] + y * WEEKDAY_STEP[0],
            x * WEEK_STEP[1] + y * WEEKDAY_STEP[1] - height)


def faces(x, y, height):
    footprint = [(x, y), (x + TILE, y), (x + TILE, y + TILE), (x, y + TILE)]
    base = [project(*corner) for corner in footprint]
    roof = [project(*corner, height) for corner in footprint]
    if height == 0:
        return [roof]
    return [[base[1], base[2], roof[2], roof[1]],
            [base[2], base[3], roof[3], roof[2]], roof]


def add_windows(tile, walls, day, light, shadow):
    rng = Random(day.toordinal())
    lit_windows, dark_windows = [], []
    for wall, columns in zip(walls, (2, 3)):
        bottom_left, bottom_right, _, top_left = wall
        height = bottom_left[1] - top_left[1]
        dx = (bottom_right[0] - bottom_left[0]) / columns
        dy = (bottom_right[1] - bottom_left[1]) / columns
        for floor in range(int(height / 9)):
            for column in range(columns):
                offset = column + 0.18
                x = bottom_left[0] + offset * dx
                y = bottom_left[1] + offset * dy - floor * 9 - 3
                window = (f"M{x:.1f},{y:.1f} l{dx * 0.62:.1f},{dy * 0.62:.1f} "
                          "v-3.5 " f"l{-dx * 0.62:.1f},{-dy * 0.62:.1f} Z")
                (lit_windows if rng.random() < 0.72 else dark_windows).append(window)
    for windows, color in ((dark_windows, shadow), (lit_windows, light)):
        if windows:
            SubElement(tile, "path", d=" ".join(windows), fill=color, attrib={"aria-hidden": "true"})


def render(days, theme="midnight"):
    background, ink, empty, roof, right, left = THEMES[theme]
    earliest = min(day.date for day in days)
    sunday = earliest - timedelta(days=(earliest.weekday() + 1) % 7)
    positions = [(day, *divmod((day.date - sunday).days, 7)) for day in days]
    positions.sort(key=lambda item: (item[1] + item[2], item[1]))
    peak = max(day.count for day in days)
    buildings = []
    for day, x, y in positions:
        height = 8 + 142 * (day.count / peak) ** 0.65 if day.count else 0
        buildings.append((day, faces(x, y, height)))

    week_end = max(x for _, x, _ in positions) + 1
    platform = [project(x, y) for x, y in ((0, 0), (week_end, 0), (week_end, 7), (0, 7))]
    points = [point for _, building in buildings for face in building for point in face]
    points.extend(platform)
    min_x, max_x = min(x for x, _ in points), max(x for x, _ in points)
    min_y, max_y = min(y for _, y in points), max(y for _, y in points)
    width = max(1404, math.ceil(max_x - min_x + 152))
    height = max(811, math.ceil(max_y - min_y + 350))

    svg = Element("svg", xmlns="http://www.w3.org/2000/svg",
                  viewBox=f"0 0 {width} {height}", width=str(width), height=str(height),
                  role="img", attrib={"aria-labelledby": "title description"})
    SubElement(svg, "title", id="title").text = "CommitCity contribution skyline"
    total = sum(day.count for day in days)
    latest = max(day.date for day in days)
    date_range = f"{earliest:%b %Y} – {latest:%b %Y}"
    SubElement(svg, "desc", id="description").text = (
        f"{date_range}  ·  {total:,} contributions. Each tile is a day. Taller buildings represent more contributions."
    )
    SubElement(svg, "rect", width=str(width), height=str(height), rx="24", fill=background)
    is_night = theme == "midnight"
    if is_night:
        light_effects = (
            f'.city-accent{{fill:{CITY_LIGHT["accent"]}}}'
            f'.city-tiles polygon{{stroke:{CITY_LIGHT["edge"]}}}'
            f'.city-platform{{filter:drop-shadow(0 5px 6px {CITY_LIGHT["shadow"]}35)}}'
        )
        SubElement(svg, "style").text = light_styles(CITY, CITY_LIGHT, light_effects)
        pattern = SubElement(SubElement(svg, "defs"), "pattern", id="city-grid",
                             width="60", height="60", patternUnits="userSpaceOnUse")
        SubElement(pattern, "path", d="M0 60V0H60", fill="none", stroke=CITY["grid"],
                   attrib={"stroke-opacity": "0.30"})
        SubElement(svg, "rect", width=str(width), height=str(height), rx="24", fill="url(#city-grid)")
    muted = CITY["muted"] if is_night else ink
    header = SubElement(svg, "g", fill=ink, attrib={"font-family": "system-ui, sans-serif"})
    SubElement(header, "text", x="18", y="62", attrib={
        "font-size": "46", "font-weight": "700",
    }).text = "CommitCity"
    command = SubElement(header, "text", x="18", y="97", attrib={
        "font-family": "ui-monospace, SFMono-Regular, Consolas, monospace",
        "font-size": "23", "font-weight": "600",
    })
    command_accent = right if theme == "daylight" else roof
    span_days = (latest - earliest).days + 1
    SubElement(command, "tspan", fill=command_accent, attrib={"class": "city-accent"}).text = "$"
    SubElement(command, "tspan").text = f" commitcity --last {span_days}d"
    SubElement(command, "tspan", fill=muted, attrib={"font-size": "20"}).text = (
        "  # one building per active day"
    )
    for label, x, y, size, color, align, weight in (
        (f"{total:,}", width - 18, 62, 46, roof if theme != "daylight" else right, "end", 700),
        ("Contributions", width - 18, 97, 24, muted, "end", 400),
    ):
        SubElement(header, "text", x=str(x), y=str(y), fill=color, attrib={
            "font-size": str(size), "text-anchor": align, "font-weight": str(weight),
            **({"class": "city-accent"} if align == "end" and size == 46 else {}),
        }).text = label

    offset_x = (width - max_x - min_x) / 2 + 10
    offset_y = (height - max_y - min_y) / 2 - 10
    transform = f"translate({offset_x:.2f} {offset_y:.2f})"
    city = SubElement(svg, "g", transform=transform, attrib={"class": "city-tiles"})
    outline = " L ".join(f"{x:.2f},{y:.2f}" for x, y in platform)
    SubElement(city, "path", d=f"M {outline} Z", fill=empty, stroke=muted,
               attrib={"stroke-opacity": "0.32", "class": "city-platform"})
    for day, building in buildings:
        tile = SubElement(city, "g")
        SubElement(tile, "title").text = f"{day.date} · {day.count} contributions"
        roof_color = roof
        if is_night and day.count:
            roof_color = NIGHT_ROOFS[min(2, int(3 * day.count / peak))]
        colors = (right, left, roof_color) if day.count else (empty,)
        for face, color in zip(building, colors):
            points_attr = " ".join(f"{x:.2f},{y:.2f}" for x, y in face)
            SubElement(tile, "polygon", points=points_attr, fill=color, stroke=background,
                       attrib={"stroke-width": "0.65", "stroke-linejoin": "round"})
        if day.count:
            add_windows(tile, building[:2], day.date, CITY["windows"] if is_night else ink, background)
    labels = SubElement(svg, "g", fill=muted, transform=transform, attrib={
        "font-family": "system-ui, sans-serif", "font-size": "18",
        "text-anchor": "middle", "dominant-baseline": "central",
    })
    months = {}
    for day, week, _ in sorted(positions, key=lambda item: item[0].date):
        months.setdefault((day.date.year, day.date.month), week)
    month_starts = list(months.items())
    # A partial first month can share its first column with the next month.
    if len(month_starts) > 1 and month_starts[1][1] - month_starts[0][1] < 3:
        month_starts.pop(0)
    for (_, month), week in month_starts:
        x, y = project(week + TILE / 2, 7)
        SubElement(labels, "text", x=f"{x:.2f}", y=f"{y + 27:.2f}").text = month_abbr[month]
    for weekday, label in ((1, "Mon"), (3, "Wed"), (5, "Fri")):
        x, y = project(week_end, weekday + TILE / 2)
        SubElement(labels, "text", x=f"{x + 8:.2f}", y=f"{y + 10:.2f}", attrib={
            "font-size": "12", "text-anchor": "start",
        }).text = label
    return tostring(svg, encoding="unicode") + "\n"


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--fixture", type=Path, help="Read a saved GraphQL response")
    source.add_argument("--user", help="Fetch the calendar for this GitHub login")
    parser.add_argument("--theme", choices=THEMES, default="midnight")
    parser.add_argument("--output", type=Path, default=Path("assets/commitcity.svg"))
    parser.add_argument("--github-pair", action="store_true", help="Write fixed dark and light images for GitHub")
    parser.add_argument("--check-calendar", action="store_true", help="Report calendar totals without writing an SVG")
    args = parser.parse_args(argv)
    try:
        if args.fixture:
            payload = json.loads(args.fixture.read_text(encoding="utf-8"))
        else:
            token = os.environ.get("GITHUB_TOKEN")
            if not token:
                parser.error("Set GITHUB_TOKEN to fetch live GitHub data.")
            payload = fetch(args.user, token)
        days = parse_calendar(payload)
        if args.check_calendar:
            total = sum(day.count for day in days)
            print(f"Calendar: {days[0].date} through {days[-1].date}")
            print(f"{len(days)} calendar days · {total:,} contributions")
            return
        svg = render(days, args.theme)
        if args.github_pair:
            write_theme_pair(args.output, svg)
        else:
            args.output.parent.mkdir(parents=True, exist_ok=True)
            args.output.write_text(svg, encoding="utf-8")
    except (ValueError, OSError) as exc:
        parser.exit(1, f"commitcity: {exc}\n")


if __name__ == "__main__":
    main()
