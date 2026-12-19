# Profile customization

Edit `profile/config.json` to update the bio, links, Tokyo Night palette, projects, and skills. Project array order controls the grid. Keep each project ID unique. Run `python3 render_profile.py` to regenerate the README and static SVGs. Edit the configuration or template when changing those sections.

In VS Code, open the main README and press **⌘⇧V** to preview it.

The generated SVGs switch palettes with the host page’s color scheme. Edit `palette` and `light_palette` in `profile/config.json` for the profile panels, or `city_palette` and `city_light_palette` for the default CommitCity skyline. Each adaptive SVG contains one data snapshot. Explicit `--theme daylight` and `--theme sunset` remain fixed-color CommitCity options.
