# Touchline Value

Explore how a football player's published Transfermarkt market value could develop over five years. Search senior squad players across Europe's five major leagues, inspect valuation history and position-specific performance inputs, and compare annual forecasts with an uncertainty range.

[Open the dashboard](https://adiarun57.github.io/TouchlineValue/)

The current release contains **2,756 players**, with forecasts for **1,958**. Players with insufficient linked records remain searchable. Club crests link to official club websites.

## Run locally

The website and prepared forecasts are included. Install [Python 3.13](https://www.python.org/downloads/) and [Git](https://git-scm.com/downloads) first. The prepared dashboard requires only Python's standard library.

```sh
git clone https://github.com/AdiArun57/TouchlineValue.git
cd TouchlineValue
python -m http.server 8080 --bind 127.0.0.1 --directory dist
```

Open [localhost:8080](http://127.0.0.1:8080). Keep the terminal running while using the dashboard. Press Ctrl+C to stop it.

On Windows, use `py` in place of `python` if that is your installed Python command. On macOS or Linux, the command may be `python3`. If port 8080 is busy, use 8081 in both the command and browser address.

You can also download the repository ZIP from **Code → Download ZIP**, extract it, and open a terminal in the extracted project folder. Run the same server command there.

### Local troubleshooting

| Symptom | What to check |
| --- | --- |
| Player data does not load | Serve the `dist` directory using the command above. Open the HTTP localhost URL. Double-clicking `index.html` uses a file URL and browsers may block JSON loading. |
| Python command is unavailable | Verify the Python installation and try `py --version` or `python3 --version`. |
| The browser shows a directory listing | Start the command from the project folder and include `--directory dist`. |
| A chart has no forecast | Some players have insufficient linked records. Search for João Gomes or Erling Haaland to check a populated example. |
| A club badge is missing | The dashboard uses compressed local crests, then tries the original ESPN image as a fallback. The fallback and external club links require internet access. |

## Rebuild and check

Create a virtual environment before installing the pinned training dependencies.

```sh
python -m venv .venv
```

Activate it on Windows PowerShell with `.venv\Scripts\Activate.ps1`, or on macOS and Linux with `source .venv/bin/activate`. Then run the following commands.

```sh
python -m pip install -r requirements.txt
python fetch_data.py data
python build_forecasts.py data
python -m unittest discover -s tests -v
```

The fetcher downloads published archives and reuses existing files. Training replaces `dist/players.json` only after all five forecasts finish. Allow several minutes for a rebuild, depending on your machine. Raw archives are kept outside Git.

Checks cover transferred players with missing birth dates, ambiguous identities, conflicting birthdays, training date boundaries, missing performance inputs, forecast dates and ranges, João Gomes's identity, and the recorded five-year comparison with the age baseline.

## Forecast design

Each horizon has its own gradient boosting model. The starting value and previous valuation trend anchor the estimate. Position and age before or after a position-specific age reference allow different development patterns for attackers, midfielders, defenders and goalkeepers. The age references are 25, 26, 27 and 29 respectively. The model learns their effect from historical outcomes.

| Position | Football inputs |
| --- | --- |
| Attacker | Goals and assists per 90, starts among appearances, matches with a goal contribution, output against stronger and weaker opponents |
| Midfielder | Progressive passing or a labeled final-third passing proxy, ball recoveries, defensive actions, goals and assists per 90 |
| Defender | Tackles, defensive actions and times dribbled past per 90, clean sheets |
| Goalkeeper | Saves and shots faced per 90, clean sheets, club goals conceded in the goalkeeper's appearances |

Opponent strength is calculated before each match using a sequential rating. Stronger and weaker groups are split around the league median. Per-90 inputs require at least 180 tracked minutes. Missing values remain missing and are handled by the model.

Club strength, domestic league and club changes are evaluated as additional context. The pipeline joins roster and valuation records using names, birth dates and club context. For transferred players with a missing birth date and a shared name, recent club history must identify a single candidate. Ambiguous records remain unresolved.

## Backtest results

Mean absolute error in euros per player for outcomes observed in the 2026 June snapshot. Lower is better.

| Horizon | Selected model | Hold last value | Position age baseline | Players |
| --- | ---: | ---: | ---: | ---: |
| 1 year | €3,901,723 | €4,405,464 | €4,190,988 | 2,475 |
| 2 years | €5,603,374 | €7,171,862 | €6,026,784 | 2,199 |
| 3 years | €5,699,379 | €8,246,681 | €6,352,293 | 2,049 |
| 4 years | €6,388,335 | €10,083,376 | €6,790,621 | 1,752 |
| 5 years | €7,060,593 | €10,824,727 | €7,322,170 | 1,746 |

The five-year model improves on the age baseline by **3.6%** and on holding the last value by **34.8%**. Its previous version had an error of €7,804,034.

Training and model selection follow these date boundaries.

- Annual feature snapshots use information through June 30.
- Each validation forecast uses only training outcomes published by that forecast's origin.
- Candidates are selected by mean absolute euro error on the earlier 2024 and 2025 outcome folds.
- The final 2026 outcome fold is excluded from candidate selection and interval calibration.
- Production models are refitted on available labeled history after evaluation.

Candidates include log-change and direct euro-value objectives, each with position-specific inputs. The direct euro model was selected for five years. The age baseline fits a simple position-specific piecewise age curve to the same training cohorts.

The 2026 benchmark was already examined while developing the earlier version. These figures demonstrate a historical backtest improvement. A later data release is needed for a prospective evaluation. The embedded `reports` in `dist/players.json` include each candidate's errors, validation years, cohort sizes and observed interval coverage.

## Forecast ranges and limitations

Ranges use the 10th and 90th percentiles of errors from the earlier validation folds. They are widened for players with fewer than 450 tracked minutes or a starting valuation more than a year old. The five-year range covered **78.1%** of final evaluation outcomes before those widening adjustments. Coverage can change across positions, value bands and future seasons.

- **Data dates differ.** Squad evidence is dated November 10, 2026. Valuations run through June 12, 2026. Forecasts originate on June 30, 2026 and end on June 30, 2031. The site displays these dates.
- **Coverage is incomplete.** A current Transfermarkt page can exist even when downloaded archives lack a usable linked record.
- **Observed outcomes determine the evaluation cohort.** Players without a future published valuation are excluded, including some retirements. This creates survivorship bias. Future observed values can come from any league.
- **Some metrics are proxies.** Recent completed final-third passes stand in for progressive passes where necessary. Defensive actions combine tackles, interceptions, blocks and clearances using provider definitions. Shots faced and club goals conceded approximate backline context. Start share is starts among appearances, with a minutes-based fallback for missing lineups.
- **Historical roles have limits.** Position comes from the archived profile and can differ from the role played in an individual season. Contract duration and injuries currently lack sufficiently dated coverage.
- **Season timing matters.** Advanced 2020 season totals are omitted because some competitions finished after the forecast origin.
- **The model estimates published market values.** Actual negotiated transfer fees depend on additional circumstances.

## Repository layout

```text
build_forecasts.py       Identity matching, feature preparation, training and evaluation
fetch_data.py            Downloads the free source archives
requirements.txt         Pinned training dependencies
tests/test_forecasts.py  Identity, timing and forecast regression checks
dist/                   Browser application and prepared forecasts
dist/clubs.json         Club crests and official destinations
```

Update `dist/clubs.json` when new squad snapshots introduce clubs. To refresh sources, download into a fresh directory and review source URLs, snapshot dates and advanced-stat season cutoffs before rebuilding.

## Deploy your own version for free

GitHub Pages can host this static dashboard for free from a public repository. It serves the prepared forecasts without a Python server. Standard GitHub Actions runners are free for public repositories. Usage limits apply. [GitHub Pages documentation](https://docs.github.com/en/pages/getting-started-with-github-pages/creating-a-github-pages-site)

1. Sign in to GitHub and click **Fork** on this repository. Create a **public** copy under your account. You can choose a different repository name.
2. Open the fork's **Actions** tab. If GitHub asks you to enable workflows for the fork, enable them.
3. Open **Settings → Pages → Build and deployment**. Set **Source** to **GitHub Actions**.
4. Open **Actions → Deploy site → Run workflow**. Select `main` and run the workflow. No secrets or paid hosting account are required by this workflow.
5. Wait for the run to finish successfully. Open **Settings → Pages → Visit site** to get the published URL.

The default project URL has this form. Replace both names with your own account and repository names.

```text
https://YOUR_USERNAME.github.io/YOUR_REPOSITORY/
```

Publication can take up to 10 minutes. If deployment fails, open the failed run in **Actions**, expand the failing step, and check that Pages is set to GitHub Actions and the workflow is running from `main`. [GitHub workflow guide](https://docs.github.com/en/pages/getting-started-with-github-pages/using-custom-workflows-with-github-pages)

### Make changes and publish updates

Clone your fork, then edit its files locally.

```sh
git clone https://github.com/YOUR_USERNAME/YOUR_REPOSITORY.git
cd YOUR_REPOSITORY
```

The workflow in `.github/workflows/pages.yml` publishes `dist/`. It runs automatically when `dist/**` or the workflow file changes on `main`. README-only edits can be committed without triggering a website deployment.

For a forecast refresh, rebuild locally first and commit the resulting data.

```sh
python build_forecasts.py data
python -m unittest discover -s tests -v
git add dist/players.json
git commit -m "Refresh player forecasts"
git push origin main
```

For interface changes, commit the changed HTML, CSS, JavaScript and assets in `dist/`. The dashboard uses relative asset paths so a different repository name works.

Before sharing your fork, update the GitHub links in `dist/index.html` to point to your repository and issue tracker. Replace the absolute `og:image` URL with your published `assets/social.png` URL. Page titles and descriptions are in `dist/index.html`; the share image, favicon and app icon are in `dist/assets/`. The footer uses the current year automatically. The custom `404.html` detects the repository prefix on the default GitHub Pages project URL and uses the root path on a custom domain.

The default GitHub Pages address includes HTTPS and needs no domain purchase. A custom domain is optional and usually has a separate registration cost. The existing hosted project has independent deployment settings; your fork needs only the included GitHub Pages workflow.

### Website quality checks

Browser tests run automatically in GitHub Actions on pushes and pull requests. They cover desktop and mobile search, filters, the player placeholder, club links, annual values, history controls, navigation, dialogs, loading-error recovery, long names, reduced motion and containment at 320, 390, 768, 1024 and 1440 pixels.

To run them locally, install Node.js 22+ alongside Python, then run:

```sh
npm ci
npx playwright install chromium
npm run test:ui
```

The test runner starts its own local web server. Open `playwright-report/index.html` for the results. Node and Playwright are development tools only; serving `dist/` still requires no npm installation. Player portraits currently use a local SVG silhouette, with no external image requests.

If the optional design-taste GATE cannot start a browser on Windows, use an unrestricted terminal with the installed Edge executable selected through `CHROME_PATH`. The design skill is installed separately and is not required to run this project. See [the latest design-check report](DESIGN_CHECK_REPORT.md) for its remaining dashboard-specific findings.

The dashboard includes a mobile navigation panel, keyboard focus indicators and skip link, responsive charts and scrollable tables, loading and empty states, a retryable data error, copy-link feedback, a custom 404 page, favicon, page metadata, and privacy and use notes. Club crests use compressed WebP thumbnails with the original source as a fallback. Manrope is served locally under its included font licence.

Before publishing UI changes, check at 390 px width, test keyboard navigation and the mobile menu, verify search and clearing filters, copy a player link, and inspect the model table. To check the 404 page on GitHub Pages, open an unknown path below your project URL and use its dashboard link. Standard Python `http.server` returns its own response for unknown paths; preview the custom page locally at `/404.html`.

## Sources and attribution

- [dcaribou/transfermarkt-datasets](https://github.com/dcaribou/transfermarkt-datasets) supplies archived Transfermarkt valuations and historical match records.
- [11footy, November 2026 release](https://github.com/fm-devlab/11footy-dataset/releases/tag/11footy-2026-11-10) supplies squad evidence under [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/). Records are joined, filtered and relabeled for this dashboard.
- [worldfootballR data](https://github.com/JaseZiv/worldfootballR_data) supplies archived FBref statistics and player mappings.
- [Top 5 Football Dataset](https://github.com/m-mahadi/top5-football-dataset) supplies recent season statistics.
- [ESPN](https://www.espn.com/soccer/) supplies club crest images.

Dataset and image rights remain with their respective sources. Review their terms before redistributing data or using the project commercially.
