# Profile analytics

The charts use public GitHub data for UncleTien. The public repository count comes from the GitHub user API. Stars and Linguist byte totals cover owned, original public repositories, excluding forks and this profile repository. The compact language bar shows the share of repository bytes classified by GitHub, including notebooks.

The contribution pie chart groups daily totals from the logged-out GitHub contribution calendar over the trailing 365 days. It includes the five most active months and groups the rest under Other months. The first and last months may represent partial months. The heatmap shows the same window by day. The current streak counts consecutive active days ending on the snapshot date, or on the preceding day if there is no contribution today. The longest streak is measured within the displayed window.

The weekly workflow regenerates only the SVG files under `assets/analytics/`. Run `python3 scripts/refresh_analytics.py` from the repository to refresh locally. Automated REST requests use the repository's built-in GitHub Actions token. Calendar requests are unauthenticated. If GitHub stops returning expected dates or counts, the refresh fails before replacing the charts.

- [Public user API](https://api.github.com/users/UncleTien)
- [Public repositories API](https://api.github.com/users/UncleTien/repos?type=owner)
- [Public contribution calendar](https://github.com/users/UncleTien/contributions)
- [Technology icons from Simple Icons](https://github.com/simple-icons/simple-icons)
