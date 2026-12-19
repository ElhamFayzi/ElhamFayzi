"""Render GitHub metrics using CommitCity's calendar and GitHub's public REST API."""
import argparse
import json
import os
from collections import Counter
from datetime import date, timedelta
from pathlib import Path
from urllib.parse import quote, urlencode
from urllib.request import Request, urlopen
from xml.etree import ElementTree as ET

from commitcity import Day
from profile_theme import light_styles
from render_profile import ASSETS, ROOT, canvas, load_config, rect, text, write_svg

SNAPSHOT = ROOT / "profile/metrics.json"
CALENDAR = ROOT / "assets/commitcity.svg"


def read_calendar(path):
    svg = ET.parse(path)
    days = []
    for node in svg.findall("./{*}g/{*}g/{*}title"):
        day, _, count, _ = node.text.split()
        days.append(Day(date.fromisoformat(day), int(count)))
    if not days:
        raise ValueError("No contribution dates found in the CommitCity SVG.")
    return days


def calendar_metrics(days):
    end = max(day.date for day in days)
    start = max(min(day.date for day in days), end - timedelta(days=364))
    contributions = sum(day.count for day in days if start <= day.date <= end)
    return {
        "start": start.isoformat(), "end": end.isoformat(),
        "days": (end - start).days + 1, "contributions": contributions,
    }


def github_get(path, token, **query):
    url = "https://api.github.com" + path
    if query:
        url += "?" + urlencode(query)
    headers = {"Accept": "application/vnd.github+json", "User-Agent": "CommitCity-profile-metrics"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    with urlopen(Request(url, headers=headers), timeout=20) as response:
        return json.load(response)


def collect_metrics(login, days, token):
    metrics = calendar_metrics(days)
    login_path = quote(login, safe="")
    languages = Counter()
    public_source_repos = 0
    page = 1
    while True:
        repositories = github_get(f"/users/{login_path}/repos", token, type="owner", per_page=100, page=page)
        for repo in repositories:
            if not repo["fork"] and not repo["private"]:
                public_source_repos += repo["name"].casefold() != login.casefold()
                repo_path = quote(repo["name"], safe="")
                languages.update(github_get(f"/repos/{login_path}/{repo_path}/languages", token))
        if len(repositories) < 100:
            break
        page += 1
    search = github_get(
        "/search/issues", token, per_page=1,
        q=f'is:pr is:public author:{login} created:{metrics["start"]}..{metrics["end"]}',
    )
    if search["incomplete_results"]:
        raise ValueError("GitHub returned incomplete pull request search results.")
    return {
        **metrics,
        "public_source_repos": public_source_repos,
        "public_pull_requests": search["total_count"],
        "language_bytes": dict(languages),
    }


def language_segments(language_bytes):
    counts = Counter({name: size for name, size in language_bytes.items() if size > 0})
    leading = counts.most_common(4)
    other = sum(counts.values()) - sum(size for _, size in leading)
    return leading + ([("Other languages", other)] if other else [])


def render_metrics(metrics, palette, light_palette=None):
    repo_count = metrics.get("public_source_repos")
    repo_value = "—" if repo_count is None else f"{repo_count:,}"
    stats = (
        ("Contributions", f'{metrics["contributions"]:,}', f'{metrics["days"]} calendar days', "cyan"),
        ("Public source repos", repo_value, "", "lavender"),
        ("Pull requests", f'{metrics["public_pull_requests"]:,}', "Public PRs", "green"),
    )
    total = sum(metrics["language_bytes"].values())
    languages = language_segments(metrics["language_bytes"])
    root = canvas(900, 263, "GitHub developer metrics", ". ".join(
        f"{label}: {value}" + (f". {scope}" if scope else "") for label, value, scope, _ in stats
    ) + ". Language composition in publicly owned non-fork repositories: " + (
        ", ".join(f"{name} {size / total:.1%}" for name, size in languages) or "No detected languages"
    ))
    if light_palette:
        ET.SubElement(root, "style").text = light_styles(palette, light_palette)
    for index, (label, value, scope, accent) in enumerate(stats):
        x = 1 + index * 302
        rect(root, x, 1, 294, 112, palette["card"], 11, palette["border"])
        text(root, x + 17, 28, label, 15, palette["muted"])
        text(root, x + 17, 67, value, 33, palette[accent], **{"font-weight": "600"})
        if scope:
            text(root, x + 17, 95, scope, 13, palette["muted"])
    rect(root, 1, 125, 898, 137, palette["card"], 11, palette["border"])
    text(root, 19, 151, "Repository language composition", 16, palette["text"])
    text(root, 19, 173, "GitHub Linguist bytes in public, non-fork repositories", 13, palette["muted"])
    if not languages:
        text(root, 19, 216, "No detected languages", 15, palette["muted"])
        return root
    colors = ("blue", "amber", "green", "lavender", "muted")
    x = 19
    for index, (name, size) in enumerate(languages):
        key = "muted" if name == "Other languages" else colors[index]
        width = 862 * size / total
        rect(root, round(x, 2), 188, round(width, 2), 8, palette[key], 2)
        x += width
        col, row = index % 3, index // 3
        legend_x, legend_y = 19 + col * 287, 219 + row * 23
        rect(root, legend_x, legend_y - 8, 9, 9, palette[key], 2)
        text(root, legend_x + 16, legend_y, f"{name} {size / total:.1%}", 13, palette["muted"])
    return root


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--snapshot", type=Path, default=SNAPSHOT, help="Read or save a metrics data snapshot")
    parser.add_argument("--offline", action="store_true", help="Render the saved snapshot without calling GitHub")
    parser.add_argument("--output-dir", type=Path, default=ASSETS)
    args = parser.parse_args()
    config = load_config()
    if args.offline:
        metrics = json.loads(args.snapshot.read_text(encoding="utf-8"))
    else:
        metrics = collect_metrics(config["login"], read_calendar(CALENDAR), os.environ.get("GITHUB_TOKEN"))
        args.snapshot.write_text(json.dumps(metrics, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    write_svg("metrics", render_metrics(metrics, config["palette"], config["light_palette"]), args.output_dir)


if __name__ == "__main__":
    main()
