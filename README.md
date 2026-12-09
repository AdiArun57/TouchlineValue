# Touchline Value

Private dashboard for five-year forecasts of published Transfermarkt market values. The output is a static website. Training and data preparation run offline after downloading the published datasets.

## Run locally

The dashboard includes its built player dataset. From this folder, run:

```powershell
python -m http.server 8080 --bind 127.0.0.1 --directory dist
```

Open [the dashboard](http://127.0.0.1:8080) in your browser.

## Reproduce the model

```powershell
python -m pip install -r requirements.txt
python fetch_data.py data
python build_forecasts.py data
```

The rebuild replaces `dist/players.json` after all forecasts finish. Source files remain in `data/`. The fetch script reuses downloaded files. To rebuild from a later release, use a fresh data folder and update the source URLs and sample cutoffs as needed.

The profile uses `dist/clubs.json` for club crests and destinations. Update that file when a refreshed squad list adds clubs. Each entry uses the squad's exact club name, an ESPN crest URL, and the club's official website or official Instagram URL.

## Coverage and evaluation

The 11footy squad snapshot identifies players with current-season squad or appearance evidence. Players with no preceding Transfermarkt valuation linked to their roster profile remain searchable and show insufficient data. Dated records come from third-party archives. Check the dashboard for the roster date, valuation cutoff and forecast origin.

The model fits separate gradient-boosted forecasts for years one through five using June snapshots of known values and playing history. The outcome is the log change in published value. The training table requires domestic-league appearance evidence at the forecast origin. Future valuations can come from any league. Valuations with missing future records are excluded, including some retirements. Sparse or missing annual performance inputs are passed through as missing features.

Club strength, club changes, and league are tested together as optional context. The historic position field comes from the player profile and can differ from the role played in a given season. Contract length and injury history lack dated coverage in this release. June 2020 advanced stats are omitted because some leagues finished after the forecast origin.

Each rolling backtest trains only on outcomes published by its forecast origin. Model selection compares median absolute log error on the earlier folds. The dashboard reports mean absolute euro error for the final held-out cohort and two baselines. The plots use the 10th and 90th percentiles of rolling forecast errors, widened for players with less match evidence. Coverage is conditional on a future published valuation.

Historical progressive passes and recent completed final-third passes use different definitions. The dashboard marks the latter as a proxy. Defensive contributions are tackles, interceptions, blocks and clearances where all four are available. Goalkeeper shot volume and team goals allowed are backline proxies. Start share uses starts among tracked appearances. Missing lineup starts use a minutes-played proxy.

## Sources

- Transfermarkt valuations and historical match records via [dcaribou/transfermarkt-datasets](https://github.com/dcaribou/transfermarkt-datasets)
- 11footy squad data from the [November 2026 release](https://github.com/fm-devlab/11footy-dataset/releases/tag/11footy-2026-11-10), licensed under [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/). The dashboard joins, filters and relabels those records.
- Archived FBref statistics and player mapping via [worldfootballR](https://github.com/JaseZiv/worldfootballR_data)
- Recent advanced-stat coverage via [Top 5 Football Dataset](https://github.com/m-mahadi/top5-football-dataset)
