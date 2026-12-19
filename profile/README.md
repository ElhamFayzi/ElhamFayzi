# Profile customization

Edit `profile/config.json` to update the bio, links, Tokyo Night palette, projects, and skills. Project array order controls the grid. Keep each project ID unique. Run `python3 render_profile.py` to regenerate the README and static SVGs. Edit the configuration or template when changing those sections.

## Metrics

Run `python3 profile_metrics.py` to refresh the metrics snapshot and card. The contribution total uses up to 365 days ending on the last date in CommitCity’s GitHub-sourced calendar. The public source repo count includes public repositories you own and excludes forks and your same-name GitHub profile repository. Public pull requests are counted by creation date over the same window. Repository language composition sums GitHub Linguist’s byte counts for publicly owned repositories, excluding forks. It measures repository contents, not coding time or individual language usage. The four languages with the most detected bytes appear individually. The remaining languages are grouped under Other languages.

The public GitHub endpoints work without a token within GitHub’s anonymous rate limits. The metrics workflow uses its built-in GitHub token and runs after a successful CommitCity update. It commits only the metrics card and snapshot. Run `python3 profile_metrics.py --offline` to reproduce the card from the checked-in snapshot. CommitCity’s synthetic calendar remains in `fixtures/synthetic.json` for offline skyline development.

In VS Code, open the main README and press **⌘⇧V** to preview it.
