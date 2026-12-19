"""Shared palettes and SVG light-mode styling for the profile."""
import json
import re
from pathlib import Path

CONFIG = Path(__file__).resolve().parent / "profile/config.json"


def load_config():
    return json.loads(CONFIG.read_text(encoding="utf-8"))


def light_styles(dark, light, extra=""):
    """Override SVG paint attributes in light mode, retaining dark fallbacks."""
    rules = []
    for key, color in light.items():
        if key in dark and dark[key] != color:
            for prop in ("fill", "stroke", "stop-color"):
                rules.append(f'[{prop}="{dark[key]}"]{{{prop}:{color}}}')
    return "@media (prefers-color-scheme: light) {\n" + "\n".join(rules) + "\n" + extra + "\n}"


# The generated light-mode blocks contain ordinary CSS rules with no nested at-rules.
LIGHT_MEDIA = re.compile(
    r"[ \t]*@media\s*\(prefers-color-scheme:\s*light\)\s*\{((?:[^{}]|\{[^{}]*\})*)\}"
)


def write_theme_pair(path, svg):
    """Write fixed dark and light assets from a single rendered SVG."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(LIGHT_MEDIA.sub("", svg), encoding="utf-8")
    path.with_stem(path.stem + "-light").write_text(
        LIGHT_MEDIA.sub(lambda match: match.group(1).strip(), svg), encoding="utf-8",
    )
