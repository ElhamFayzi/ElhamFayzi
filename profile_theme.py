"""Shared palettes and SVG light-mode styling for the profile."""
import json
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
