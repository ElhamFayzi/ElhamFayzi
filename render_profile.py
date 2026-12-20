"""Generate the static profile README and its SVG components."""
from html import escape
from pathlib import Path
from string import Template
from textwrap import wrap
from xml.etree.ElementTree import Element, SubElement, tostring

from profile_theme import light_styles, load_config, write_theme_pair

ROOT = Path(__file__).resolve().parent
ASSETS = ROOT / "assets/profile"
FONT = '"JetBrains Mono", ui-monospace, SFMono-Regular, Menlo, Consolas, monospace'
SECTION_PATHS = {
    "about": "~/about.md",
    "profile": "~/profile",
    "honors": "~/honors.log",
    "projects": "~/featured/",
    "stack": "~/stack.json",
    "metrics": "~/metrics",
    "activity": "~/contributions",
}
GLYPHS = {
    "E": ("11111", "10000", "11110", "10000", "11111"),
    "L": ("10000", "10000", "10000", "10000", "11111"),
    "H": ("10001", "10001", "11111", "10001", "10001"),
    "A": ("01110", "10001", "11111", "10001", "10001"),
    "M": ("10001", "11011", "10101", "10001", "10001"),
    "F": ("11111", "10000", "11110", "10000", "10000"),
    "Y": ("10001", "01010", "00100", "00100", "00100"),
    "Z": ("11111", "00010", "00100", "01000", "11111"),
    "I": ("11111", "00100", "00100", "00100", "11111"),
    " ": ("00000",) * 5,
}


def canvas(width, height, title, description=None):
    root = Element("svg", xmlns="http://www.w3.org/2000/svg", width=str(width), height=str(height),
                   viewBox=f"0 0 {width} {height}", role="img", attrib={"font-family": FONT})
    SubElement(root, "title").text = title
    if description:
        SubElement(root, "desc").text = description
    return root


def write_svg(name, root, output=ASSETS):
    write_theme_pair(output / f"{name}.svg", tostring(root, encoding="unicode") + "\n")


def text(parent, x, y, value, size, color, **attrs):
    node = SubElement(parent, "text", x=str(x), y=str(y), fill=color,
                      attrib={"font-size": str(size), **attrs})
    node.text = value
    return node


def rect(parent, x, y, width, height, fill, radius=0, stroke="none", **attrs):
    return SubElement(parent, "rect", x=str(x), y=str(y), width=str(width), height=str(height),
                      fill=fill, rx=str(radius), stroke=stroke, attrib=attrs)


def render_terminal(config):
    palette = config["palette"]
    rows = []
    baseline = 174
    details = []
    for field in config["details"]:
        if field.get("space_before"):
            baseline += 35
        rows.append(f'    <text x="438" y="{baseline}" fill="{palette["cyan"]}">{escape(field["label"])}</text>')
        for line in field["lines"]:
            fit = ' textLength="720" lengthAdjust="spacingAndGlyphs"' if len(line) > 46 else ""
            rows.append(f'    <text x="632" y="{baseline}" fill="{palette["text"]}"{fit}>{escape(line)}</text>')
            baseline += 35
        baseline += 7
        details.append(f'{field["label"].capitalize()}: {" / ".join(field["lines"])}.')
    command_width = 15 * len(config["command"])
    template = Template((ROOT / "profile/terminal.svg.template").read_text(encoding="utf-8"))
    height = max(445, baseline + 32)
    light = config["light_palette"]
    styles = light_styles(palette, light, (
        f'.control-yellow{{fill:{light["control_yellow"]}}}'
        f'.control-green{{fill:{light["control_green"]}}}'
    ))
    return template.substitute(
        **palette, light_styles=styles, name=escape(config["name"]), prompt_user=escape(config["prompt_user"]),
        command=escape(config["command"]), command_width=command_width,
        command_steps=len(config["command"]), cursor_x=309 + command_width,
        description=escape("EF monogram. " + " ".join(details)), details="\n".join(rows),
        height=height, frame_height=height - 2, divider_height=height - 180,
    )


def render_hero(config):
    palette = config["palette"]
    root = canvas(900, 176, config["name"], config["subtitle"])
    # Pixel glyphs give the embedded ASCII name stable spacing across browser fonts.
    rows = ["0".join(GLYPHS[letter][row] for letter in config["name"].upper()) for row in range(5)]
    step_x = min(10, 680 / len(rows[0]))
    left = (900 - step_x * len(rows[0])) / 2
    group = SubElement(root, "g", attrib={"class": "nameplate"})
    for row, pixels in enumerate(rows):
        for col, pixel in enumerate(pixels):
            if pixel == "1":
                rect(group, round(left + col * step_x, 2), 20 + 15 * row,
                     round(step_x * 0.9, 2), 13, palette["cyan"])
    text(root, 450, 148, config["subtitle"], 23, palette["text"], **{"text-anchor": "middle", "class": "hero-subtitle"})
    SubElement(root, "style").text = (
        "@media(prefers-color-scheme: light){.hero-subtitle{fill:#354568}.nameplate rect{fill:#156a88}}"
    )
    # Keep canvas transparent so the banner follows GitHub's surrounding theme.
    return root


def render_section_path(config, path):
    palette = config["palette"]
    light = config["light_palette"]
    root = canvas(14 + len(f"❯ {path}") * 9, 30, path)
    SubElement(root, "style").text = light_styles(
        {shade: palette[shade] for shade in ("cyan", "lavender", "text")}, light
    )
    line = text(root, 0, 20, "", 15, palette["text"],
                **{"font-weight": "600", "xml:space": "preserve"})
    SubElement(line, "tspan", fill=palette["cyan"]).text = "❯ "
    SubElement(line, "tspan", fill=palette["lavender"]).text = "~/"
    SubElement(line, "tspan", fill=palette["text"]).text = path.removeprefix("~/")
    return root


def render_prompt(config, command="", args="", footer=False):
    palette = config["palette"]
    prompt = config["prompt_user"] + ":~$"
    label = " ".join(filter(None, (prompt, command, args)))
    width = 14 + len(label) * 9 + (16 if footer else 0)
    root = canvas(width, 30, label)
    SubElement(root, "style").text = """
      @media (prefers-color-scheme: light) {
        .user { fill:#38601d } .path { fill:#16607c }
        .command { fill:#7044a9 } .args { fill:#344365 }
      }
      @keyframes blink { 50% { opacity:0 } }
      .cursor { animation:blink 1.1s step-end 5 }
      @media (prefers-reduced-motion: reduce) { .cursor { animation:none } }
    """
    line = text(root, 0, 20, "", 15, palette["text"], **{"font-weight": "600", "xml:space": "preserve"})
    for value, shade, css in (
        (config["prompt_user"], "green", "user"), (":~$", "cyan", "path"),
        (" " + command if command else "", "lavender", "command"),
        (" " + args if args else "", "text", "args"),
    ):
        SubElement(line, "tspan", fill=palette[shade], attrib={"class": css}).text = value
    if footer:
        cursor_color = config["light_palette"]["cyan"]
        SubElement(root, "style").text = f"@media (prefers-color-scheme: light) {{.cursor{{fill:{cursor_color}}}}}"
        rect(root, width - 20, 8, 8, 15, palette["cyan"], 1, **{"class": "cursor"})
    return root


def render_project(config, project, height, lines):
    palette = config["palette"]
    width = 442
    root = canvas(width, height, project["name"], project_label(project))
    SubElement(root, "style").text = light_styles(palette, config["light_palette"])
    rect(root, 1, 1, width - 2, height - 2, palette["card"], 11, palette["border"])
    SubElement(root, "path", d="M21 20h14v15H21zm3 3v9m0 0h11", fill="none", stroke=palette["blue"])
    text(root, 46, 33, project["name"], 18, palette["blue"], **{"font-weight": "600"})
    if project.get("url"):
        text(root, 411, 33, "↗", 17, palette["muted"])
    description, award, stack = lines
    for row, line in enumerate(description):
        text(root, 21, 62 + row * 18, line, 13, palette["text"])
    for row, line in enumerate(award):
        text(root, 21, 70 + (len(description) + row) * 18, line, 13, palette["amber"])
    stack_y = height - 18 - (len(stack) - 1) * 18
    SubElement(root, "circle", cx="25", cy=str(stack_y - 4), r="4", fill=palette["blue"])
    for row, line in enumerate(stack):
        text(root, 38, stack_y + row * 18, line, 13, palette["muted"])
    return root


def write_project_cards(config):
    projects = config["projects"]
    if not projects:
        return
    cards = [
        (wrap(project["description"], width=51),
         wrap(project.get("achievement", ""), width=51),
         wrap(project["stack"], width=47))
        for project in projects
    ]
    height = max(161, max(
        66 + 18 * sum(map(len, lines)) + (8 if lines[1] else 0) for lines in cards
    ))
    for project, lines in zip(projects, cards):
        card = render_project(config, project, height, lines)
        write_svg(f'project-{project["id"]}', card)


def project_label(project):
    return " ".join(filter(None, (project["description"], project.get("achievement"), project["stack"])))


def honors_description(honors):
    return " ".join(
        f'{category}. ' + " ".join(
            f'{award.get("accessible_label", award["label"].capitalize())}: {award["title"]}.'
            + (f' {award["detail"]}.' if award.get("detail") else "")
            for award in awards
        )
        for category, awards in honors.items()
    )


def render_honors(config):
    palette = config["palette"]
    accents = {"GOLD": "amber", "BRONZE": "bronze", "HON. MENTION": "slate_blue",
               "FELLOWSHIP": "lavender", "AWARD": "cyan"}
    width, label_x, description_x = 750, 12, 156
    rows = []
    y = 21
    for category, awards in config["honors"].items():
        if rows:
            y += 13
        rows.append((label_x, y, category.upper(), 13, "muted", {"letter-spacing": "1.1"}))
        y += 25
        for award in awards:
            label = award["label"]
            rows.append((label_x, y, f"[{label}]", 15, accents[label], {"font-weight": "600"}))
            for key, shade, step in (("title", "text", 20), ("detail", "muted", 18)):
                for line in wrap(award.get(key, ""), width=62, break_on_hyphens=False):
                    rows.append((description_x, y, line, 15, shade, {}))
                    y += step
            y += 3

    root = canvas(width, y + 2, "Honors", honors_description(config["honors"]))
    colors = {shade: palette[shade] for shade in ("text", "muted", *accents.values())}
    SubElement(root, "style").text = light_styles(colors, config["light_palette"])
    for x, baseline, value, size, shade, attrs in rows:
        text(root, x, baseline, value, size, palette[shade], **attrs)
    return root


def render_stack(config):
    palette = config["palette"]
    # Measure each row before creating the canvas so added skills can wrap.
    lines = []
    left, right = 200, 876
    y = 72
    for label, entries in config["stack"].items():
        x = left
        lines.append((label, y, []))
        for mark, name in entries:
            chip_width = 53 + len(name) * 9
            if x > left and x + chip_width > right:
                y += 37
                x = left
                lines.append(("", y, []))
            lines[-1][2].append((mark, name, x))
            x += chip_width
        y += 46
    height = y - 12
    root = canvas(900, height, "Technical stack", ". ".join(
        f'{label}: {", ".join(name for _, name in entries)}' for label, entries in config["stack"].items()
    ))
    light = config["light_palette"]
    styles = light_styles(palette, light, (
        f'.technology-icon{{fill:{light["technology_icon"]}}}'
        f'.control-amber{{fill:{light["control_yellow"]}}}'
        f'.control-green{{fill:{light["control_green"]}}}'
    ))
    SubElement(root, "style").text = styles
    rect(root, 1, 1, 898, height - 2, palette["panel"], 12, palette["border"])
    rect(root, 2, 2, 896, 35, palette["surface"], 10)
    for index, color in enumerate(("red", "amber", "green")):
        SubElement(root, "circle", cx=str(21 + 14 * index), cy="19", r="4", fill=palette[color], attrib={"class": f"control-{color}"})
    text(root, 450, 24, "zsh · ~/stack", 13, palette["muted"], **{"text-anchor": "middle"})
    for label, y, chips in lines:
        if label:
            text(root, 24, y + 5, label, 15, palette["muted"])
        for mark, name, x in chips:
            rect(root, x, y - 15, 32, 30, palette["border"], 5, **{"class": "technology-icon"})
            text(root, x + 16, y + 4, mark, 12, palette["cyan"], **{"text-anchor": "middle"})
            text(root, x + 40, y + 5, name, 15, palette["text"])
    return root


def image(path, label, width=None, link=None):
    size = f' width="{width}"' if width else ""
    # GitHub applies its appearance setting to the anchor's theme fragment.
    variants = []
    for mode, src in (("dark", path), ("light", path.removesuffix(".svg") + "-light.svg")):
        target = f'{escape(link or src)}#gh-{mode}-mode-only'
        variants.append(f'<a href="{target}"><img src="{src}" alt="{escape(label)}"{size}></a>')
    return "".join(variants)


def heading(section):
    path = SECTION_PATHS[section]
    anchor = path.removeprefix("~/").rstrip("/").split(".", 1)[0]
    return f'<a name="{anchor}"></a>\n<h2>{image(f"assets/profile/heading-{section}.svg", path)}</h2>'


def render_readme(config):
    sections = [f'<h1 align="center">{image("assets/profile/hero.svg", config["name"] + " — " + config["subtitle"], 900)}</h1>']
    links = ' &nbsp;·&nbsp; '.join(f'<a href="{escape(url)}">{escape(label)} ↗</a>' for label, url in config["links"])
    sections.append(f'<p align="center">{links}</p>')
    sections.extend((heading("about"), config["about"], heading("profile")))
    details = " ".join(f'{field["label"].capitalize()}: {" / ".join(field["lines"])}.' for field in config["details"])
    sections.append(image("assets/profile-terminal.svg", f'EF monogram and developer profile. {details}', 900))
    sections.append(heading("honors"))
    sections.append(image("assets/profile/honors.svg", honors_description(config["honors"]), 750))
    sections.append(heading("projects"))
    cards = []
    for project in config["projects"]:
        card = image(f'assets/profile/project-{project["id"]}.svg',
                     f'{project["name"]}. {project_label(project)}', 442, link=project.get("url"))
        cards.append(f'<td width="50%">{card}</td>')
    rows = ["<tr>" + "".join(cards[index:index + 2]) + "</tr>" for index in range(0, len(cards), 2)]
    sections.append("<table>\n" + "\n".join(rows) + "\n</table>")
    sections.append(heading("stack"))
    stack_label = ". ".join(f'{group}: {", ".join(name for _, name in entries)}' for group, entries in config["stack"].items())
    sections.append(image("assets/profile/stack.svg", stack_label, 900))
    sections.extend((
        heading("metrics"), image("assets/profile/metrics.svg", "GitHub contribution totals, public source repositories, pull requests, and repository language composition.", 900),
        heading("activity"), image("assets/commitcity.svg", "CommitCity, a 3D skyline built from my GitHub contribution calendar"),
        '<hr>\n' + image("assets/profile/footer.svg", config["prompt_user"] + ":~$"),
    ))
    return "<!-- Generated by render_profile.py from profile/config.json. -->\n\n" + "\n\n".join(sections) + "\n"


def main():
    config = load_config()
    write_theme_pair(ROOT / "assets/profile-terminal.svg", render_terminal(config))
    write_svg("hero", render_hero(config))
    for section, path in SECTION_PATHS.items():
        write_svg(f"heading-{section}", render_section_path(config, path))
    write_svg("honors", render_honors(config))
    write_project_cards(config)
    write_svg("stack", render_stack(config))
    write_svg("footer", render_prompt(config, footer=True))
    (ROOT / "README.md").write_text(render_readme(config), encoding="utf-8")


if __name__ == "__main__":
    main()
