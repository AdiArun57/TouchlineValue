# Touchline Value

Explore how a football player's published Transfermarkt market value could develop over five years. Search senior squad players across Europe's five major leagues, inspect valuation history and position-specific performance inputs, and compare annual forecasts with an uncertainty range.

[Open the dashboard](https://adiarun57.github.io/TouchlineValue/)

The current release contains **2,756 players**, with forecasts for **1,958**. Players with insufficient linked records remain searchable. Club crests link to official club websites.

## Run locally

The website and prepared forecasts are included. Python 3.13 is the verified runtime.

```sh
git clone https://github.com/AdiArun57/TouchlineValue.git
cd TouchlineValue
python -m http.server 8080 --bind 127.0.0.1 --directory dist
```

Open [localhost:8080](http://127.0.0.1:8080). Serving the prepared website requires only Python's standard library.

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

## Public hosting

The dashboard is published with GitHub Pages. The workflow in `.github/workflows/pages.yml` deploys `dist/` when those files change on `main`. It can also be run manually from the repository's Actions tab. Rebuild forecasts locally and commit the updated `dist/players.json` to publish new predictions. The public website serves the prepared dataset and requires no Python server.

## Sources and attribution

- [dcaribou/transfermarkt-datasets](https://github.com/dcaribou/transfermarkt-datasets) supplies archived Transfermarkt valuations and historical match records.
- [11footy, November 2026 release](https://github.com/fm-devlab/11footy-dataset/releases/tag/11footy-2026-11-10) supplies squad evidence under [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/). Records are joined, filtered and relabeled for this dashboard.
- [worldfootballR data](https://github.com/JaseZiv/worldfootballR_data) supplies archived FBref statistics and player mappings.
- [Top 5 Football Dataset](https://github.com/m-mahadi/top5-football-dataset) supplies recent season statistics.
- [ESPN](https://www.espn.com/soccer/) supplies club crest images.

Dataset and image rights remain with their respective sources. Review their terms before redistributing data or using the project commercially.
