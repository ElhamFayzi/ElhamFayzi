# Profile customization

Edit `profile/config.json` to update the bio, links, Tokyo Night palette, projects, and skills. Project array order controls the grid. Keep each project ID unique. Run `python3 render_profile.py` to regenerate the README and static SVGs. Edit the configuration or template when changing those sections.

In VS Code, open the main README and press **⌘⇧V** to preview it.

GitHub selects one of two fixed SVGs using its own appearance setting. The filenames without a suffix are dark, and their `-light.svg` siblings are light. Edit `palette` and `light_palette` in `profile/config.json` for the profile panels, or `city_palette` and `city_light_palette` for the default CommitCity skyline. Both files in each pair come from the same render and data snapshot. Run `python3 profile_metrics.py --offline` to refresh the metrics pair from the saved data. The skyline workflow passes `--github-pair` to publish both skyline assets. Explicit `--theme daylight` and `--theme sunset` remain fixed-color CommitCity options.
