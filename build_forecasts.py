"""Build reproducible, dated forecasts from the free data snapshots."""
import argparse
import json
import re
import unicodedata
import zipfile
from collections import defaultdict
from pathlib import Path

import numpy as np
import pandas as pd
import pyreadr
from sklearn.ensemble import HistGradientBoostingRegressor

LEAGUES = {
    "GB1": ("Premier League", "england.premier-league"),
    "ES1": ("La Liga", "spain.la-liga"),
    "L1": ("Bundesliga", "germany.bundesliga"),
    "IT1": ("Serie A", "italy.serie-a"),
    "FR1": ("Ligue 1", "france.ligue-1"),
}
POSITIONS = ("Attack", "Midfield", "Defender", "Goalkeeper")
PEAKS = dict(zip(POSITIONS, (25, 26, 27, 29)))
METRICS = {
    "Attack": {
        "goals90": "Goals / 90", "assists90": "Assists / 90", "start_share": "Starts share (proxy)",
        "return_rate": "Matches with G+A", "strong90": "G+A / 90 vs. strong teams",
        "weak90": "G+A / 90 vs. weaker teams",
    },
    "Midfield": {
        "progression": "Progressive passes / 90", "recoveries": "Ball recoveries / 90",
        "actions": "Defensive actions / 90", "ga90": "Goals + assists / 90",
    },
    "Defender": {
        "tackles": "Tackles / 90", "actions": "Defensive actions / 90",
        "beaten": "Dribbled past / 90", "clean_sheets": "Clean sheets",
    },
    "Goalkeeper": {
        "saves": "Saves / 90", "clean_sheets": "Clean sheets",
        "shots_faced": "Shots on target faced / 90", "team_conceded": "Team goals allowed / match",
    },
}
EXTRA = ("league_num", "strength", "club_move")


def normalized(name):
    ascii_name = unicodedata.normalize("NFKD", str(name).casefold()).encode("ascii", "ignore").decode()
    return re.sub("[^a-z0-9]", "", ascii_name)


def club_key(name):
    words = re.sub(r"\b(?:fc|cfc|cf|afc|sc|ac|as)\b", "", str(name), flags=re.IGNORECASE)
    return normalized(words)


def dates(frame, column):
    return pd.to_datetime(frame[column], errors="coerce")


def zipped(z, name, **options):
    with z.open(name + ".csv") as stream:
        return pd.read_csv(stream, low_memory=False, **options)


def csv(data, name, fields):
    return pd.read_csv(data / (name + ".csv.gz"), usecols=fields, low_memory=False)


def load_roster(data, profiles, identity, by_name):
    with zipfile.ZipFile(data / "players.csv.zip") as z:
        source_players = zipped(z, "players").set_index("player_id")
        snapshot = str(zipped(z, "format_version").built_at.iloc[0])[:10]
    catalog = []
    exact = defaultdict(set)
    club_names = defaultdict(set)
    club_birth = defaultdict(set)
    for row in profiles.dropna(subset=["date_of_birth", "name"]).itertuples():
        birth = row.date_of_birth.date().isoformat()
        club = club_key(row.current_club_name)
        aliases = {normalized(row.name)}
        if isinstance(row.first_name, str) and isinstance(row.last_name, str):
            aliases.add(normalized(row.first_name + " " + row.last_name))
        for alias in aliases:
            exact[alias, birth].add(int(row.Index))
            club_names[alias, club].add(int(row.Index))
        club_birth[club, birth].add(int(row.Index))

    def unique(index, key):
        candidates = index.get(key, ())
        return next(iter(candidates)) if len(candidates) == 1 else None

    for league, (_, filename) in LEAGUES.items():
        with zipfile.ZipFile(data / (filename + ".csv.zip")) as z:
            matches = zipped(z, "matches", usecols=["local_date", "home_team_id", "away_team_id"])
            fixtures = matches[matches.local_date.between(f"{snapshot[:4]}-08-01", f"{int(snapshot[:4])+1}-07-01")]
            team_ids = set(fixtures.home_team_id) | set(fixtures.away_team_id)
            memberships = zipped(z, "squad_memberships")
            teams = zipped(z, "teams").set_index("team_id").name
        recent_memberships = memberships[
            memberships.from_date.le(snapshot)
            & memberships.to_date.ge(f"{int(snapshot[:4])-3}-07-01")
        ].copy()
        recent_memberships["club_key"] = recent_memberships.team_id.map(teams).map(club_key)
        previous_clubs = recent_memberships.groupby("player_id").club_key.agg(set).to_dict()
        # Membership end dates record the last observed fixture, not contract expiry.
        active = source_players[
            source_players.current_team_id.isin(team_ids)
            & source_players.team_as_of.between(f"{snapshot[:4]}-07-01", snapshot)
            & source_players.name.notna()
        ].reset_index()
        for row in active.itertuples(index=False):
            name = normalized(row.name)
            birth = row.birth_date
            club = club_key(row.current_team_name)
            pid = None
            if pd.notna(birth):
                pid = unique(exact, (name, birth))
                if pid is None:
                    short = identity.get((normalized(row.short_name), birth[:4]))
                    if short is not None and profiles.at[short, "date_of_birth"].date().isoformat() == birth:
                        pid = short
                if pid is None:
                    same_club = unique(club_birth, (club, birth))
                    if same_club is not None:
                        other_name = normalized(profiles.at[same_club, "name"])
                        if min(len(name), len(other_name)) >= 4 and (other_name in name or name in other_name):
                            pid = same_club
            else:
                pid = by_name.get(name) or unique(club_names, (name, club))
                if pid is None:
                    # A shared name and a transfer can hide an otherwise complete record.
                    # Require one candidate across all recently observed clubs.
                    candidates = set()
                    for former_club in previous_clubs.get(row.player_id, ()):
                        candidates.update(club_names.get((name, former_club), ()))
                    if len(candidates) == 1:
                        pid = next(iter(candidates))
                if pid is not None:
                    birth = profiles.at[pid, "date_of_birth"].date().isoformat()
            catalog.append({
                "id": int(row.player_id), "tm": pid, "name": row.name, "club": row.current_team_name,
                "league": league, "birth": birth if pd.notna(birth) else None,
                "pos": {"forward": "Attack", "midfielder": "Midfield", "defender": "Defender",
                        "goalkeeper": "Goalkeeper"}.get(row.usual_position_group),
            })
    return snapshot, list({p["id"]: p for p in catalog}.values())


def game_context(games):
    rating = defaultdict(lambda: 1500.0)
    rows = []
    for match in games.sort_values(["date", "game_id"]).itertuples(index=False):
        home_key = (match.competition_id, match.home_club_id)
        away_key = (match.competition_id, match.away_club_id)
        home, away = rating[home_key], rating[away_key]
        population = [v for (league, _), v in rating.items() if league == match.competition_id]
        middle = np.median(population)
        rows.extend((
            (match.game_id, match.home_club_id, home, away >= middle, match.away_club_goals),
            (match.game_id, match.away_club_id, away, home >= middle, match.home_club_goals),
        ))
        expected = 1 / (1 + 10 ** ((away - home - 55) / 400))
        score = (1 + np.sign(match.home_club_goals - match.away_club_goals)) / 2
        delta = 24 * (score - expected)
        rating[home_key], rating[away_key] = home + delta, away - delta
    return pd.DataFrame(rows, columns=["game_id", "club", "strength", "strong", "conceded"])


def performances(data, games):
    context = game_context(games)
    lineups = csv(data, "game_lineups", ["game_id", "player_id", "type"])
    lineups = lineups[lineups.game_id.isin(games.game_id)]
    lineups["starts"] = lineups.type.eq("starting_lineup").astype(int)
    lineups = lineups.groupby(["game_id", "player_id"], as_index=False).starts.max()
    app = csv(data, "appearances", [
        "game_id", "player_id", "player_club_id", "minutes_played", "goals", "assists",
    ]).rename(columns={"player_club_id": "club", "minutes_played": "minutes"})
    app = app[app.game_id.isin(games.game_id) & app.minutes.gt(0)]
    app = app.merge(games[["game_id", "date", "competition_id"]], on="game_id")
    app = app.merge(context, on=["game_id", "club"]).merge(lineups, on=["game_id", "player_id"], how="left")
    app["starts"] = app.starts.fillna(app.minutes.ge(70).astype(int))
    app["year"] = app.date.dt.year + app.date.dt.month.gt(6).astype(int)
    app["ga"] = app.goals + app.assists
    app["returned"] = app.ga.gt(0)
    app["sheet"] = app.conceded.eq(0) & app.minutes.ge(60)
    app["strong_ga"] = app.ga.where(app.strong, 0)
    app["weak_ga"] = app.ga.where(~app.strong, 0)
    app["strong_min"] = app.minutes.where(app.strong, 0)
    app["weak_min"] = app.minutes.where(~app.strong, 0)
    group = app.sort_values("date").groupby(["player_id", "year"])
    out = group.agg(minutes=("minutes", "sum"), games=("game_id", "size"), starts=("starts", "sum"),
                    goals=("goals", "sum"), assists=("assists", "sum"), returned=("returned", "mean"),
                    clean_sheets=("sheet", "sum"), strong_ga=("strong_ga", "sum"), weak_ga=("weak_ga", "sum"),
                    strong_min=("strong_min", "sum"), weak_min=("weak_min", "sum"),
                    strength=("strength", "mean"), team_conceded=("conceded", "mean"),
                    club_move=("club", "nunique"), league=("competition_id", "last")).reset_index()
    for stem in ["goals", "assists"]:
        out[stem+"90"] = 90 * out[stem] / out.minutes
    out["ga90"] = out.goals90 + out.assists90
    for stem in ["strong", "weak"]:
        out[stem+"90"] = 90 * out[stem+"_ga"] / out[stem+"_min"].where(out[stem+"_min"] >= 90)
    out["start_share"] = out.starts / out.games
    out["return_rate"] = out.returned
    return out


def advanced(data, identity):
    mapping = pd.read_csv(data / "mapping.csv", encoding_errors="replace")
    mapping["fb"] = mapping.UrlFBref.str.extract(r"/players/([^/]+)")
    mapping["tm"] = pd.to_numeric(mapping.UrlTmarkt.str.extract(r"/spieler/(\d+)")[0], errors="coerce")
    counts = mapping.groupby("fb").tm.nunique()
    ids = mapping[mapping.fb.isin(counts[counts.eq(1)].index)].drop_duplicates("fb").set_index("fb").tm
    records = []
    fields = {
        "defense": (2024, {"tackles": "Tkl_Tackles", "beaten": "Lost_Challenges"}),
        "passing": (2025, {"progression": "PrgP"}),
        "misc": (2024, {"recoveries": "Recov"}),
        "keepers": (2024, {"saves": "Saves", "shots_faced": "SoTA"}),
    }
    for table, (last, columns) in fields.items():
        stats = pyreadr.read_r(str(data / f"big5_player_{table}.rds"))[None]
        stats = stats[stats.Season_End_Year.between(2018, last) & stats.Season_End_Year.ne(2020)].copy()
        if table == "passing":
            stats["PrgP"] = stats.PrgP.fillna(stats.Prog)
        if table == "defense":
            stats["actions"] = stats[["Tkl_Tackles", "Int", "Blocks_Blocks", "Clr"]].sum(axis=1, min_count=4)
            columns["actions"] = "actions"
        stats["player_id"] = stats.Url.str.extract(r"/players/([^/]+)")[0].map(ids)
        backup = [identity.get((normalized(n), str(b)[:4])) for n, b in zip(stats.Player, stats.Born)]
        stats["player_id"] = stats.player_id.fillna(pd.Series(backup, index=stats.index, dtype=float))
        stats = stats.dropna(subset=["player_id"])
        stats["year"] = stats.Season_End_Year.astype(int)
        for label, raw in columns.items():
            clean = stats[stats[raw].notna() & stats.Mins_Per_90.gt(0)].copy()
            # FBref includes an aggregate row for some players who changed club.
            aggregate = clean.Squad.str.contains(r"\b(?:squads|clubs|teams)\b", case=False, na=False)
            group = ["player_id", "year"]
            duplicate = clean[group].apply(tuple, axis=1).isin(clean.loc[aggregate, group].apply(tuple, axis=1))
            clean = clean[~duplicate | aggregate]
            record = clean.groupby(group)[[raw, "Mins_Per_90"]].sum()
            records.append((record[raw] / record.Mins_Per_90).rename(label))
    newer = pd.read_csv(data / "player_seasons.csv", low_memory=False)
    newer["year"] = 2000 + newer.season % 100
    newer["player_id"] = [
        identity.get((normalized(n), str(b)[:4])) for n, b in zip(newer.player, newer.born)
    ]
    newer = newer.dropna(subset=["player_id"])
    newer = newer[newer.ss_minutesPlayed.gt(0)].copy()
    newer["actions"] = newer[["ss_tackles", "ss_interceptions", "ss_outfielderBlocks", "ss_clearances"]].sum(axis=1, min_count=4)
    newer["shots_faced"] = newer[["ss_saves", "ss_goalsConceded"]].sum(axis=1, min_count=2)
    columns = {"progression": "ss_accurateFinalThirdPasses", "recoveries": "ss_ballRecovery",
               "tackles": "ss_tackles", "beaten": "ss_dribbledPast", "actions": "actions",
               "saves": "ss_saves", "shots_faced": "shots_faced"}
    recent = {}
    for label, raw in columns.items():
        selected = newer[newer[raw].notna()].groupby(["player_id", "year"])[[raw, "ss_minutesPlayed"]].sum()
        recent[label] = 90 * selected[raw] / selected.ss_minutesPlayed
    historial = pd.concat(records, axis=1)
    combined = historial.combine_first(pd.DataFrame(recent))
    for name in METRICS["Midfield"] | METRICS["Defender"] | METRICS["Goalkeeper"]:
        if name in combined and name in recent:
            combined[name+"_proxy"] = combined[name].notna() & historial[name].reindex(combined.index).isna()
    return combined.reset_index()


def build_panel(data, profiles, values, identity):
    games = csv(data, "games", [
        "game_id", "date", "competition_id", "home_club_id", "away_club_id", "home_club_goals", "away_club_goals",
    ])
    games = games[games.competition_id.isin(LEAGUES) & games.home_club_goals.ge(0) & games.away_club_goals.ge(0)].copy()
    games["date"] = dates(games, "date")
    app = performances(data, games)
    enhanced = advanced(data, identity)
    common = app.merge(enhanced, on=["player_id", "year"], how="outer")
    valuation = values.set_index(["player_id", "year"]).value
    frames = []
    base_year = int(values.year.max())
    for year, year_values in values.groupby("year"):
        val = year_values
        if year == base_year:
            last_known = values[values.date.ge(pd.Timestamp(f"{year-1}-01-01"))].sort_values("date")
            val = last_known.drop_duplicates("player_id", keep="last")
        val = val.set_index("player_id")
        cross = common[common.year.eq(year)].merge(val[["value", "date"]], on="player_id", how="right")
        cross["year"] = year
        previous_keys = pd.MultiIndex.from_arrays([cross.player_id, np.full(len(cross), year-1)])
        cross["previous"] = valuation.reindex(previous_keys).to_numpy()
        frames.append(cross)
    panel = pd.concat(frames, ignore_index=True).merge(
        profiles[["date_of_birth", "position", "sub_position"]], on="player_id", how="left")
    cutoff = pd.to_datetime(panel.year.astype(str) + "-06-30")
    panel["age"] = (cutoff - panel.date_of_birth).dt.days / 365.2425
    panel["freshness"] = (cutoff - panel.date).dt.days
    panel["log_value"] = np.log1p(panel.value)
    panel["trend"] = panel.log_value - np.log1p(panel.previous)
    panel["league_num"] = panel.league.map({l: i for i, l in enumerate(LEAGUES)})
    panel["position_num"] = panel.position.map({p: i for i, p in enumerate(POSITIONS)})
    relative_age = panel.age - panel.position.map(PEAKS)
    panel["post_peak"] = relative_age.clip(lower=0)
    panel["pre_peak"] = (-relative_age).clip(lower=0)
    # Shrink insufficient per-90 samples through missing values; the model sees minutes separately.
    for pos, metrics in METRICS.items():
        for name in metrics:
            panel[pos+"_"+name] = panel[name].where(panel.position.eq(pos) & panel.minutes.ge(180))
    return panel


def baseline_age(sample, query):
    """Learn a simple piecewise age curve from the training cohort for each role."""
    output = np.zeros(len(query))
    for pos in POSITIONS:
        train = sample[sample.position.eq(pos)]
        subset = query.position.eq(pos).to_numpy()
        x = train[["pre_peak", "post_peak"]].to_numpy()
        x = np.column_stack((np.ones(len(x)), x))
        coef = np.linalg.lstsq(x, train.target, rcond=None)[0]
        basis = query.loc[subset, ["pre_peak", "post_peak"]].to_numpy()
        output[subset] = coef[0] + basis @ coef[1:]
    return output


def fit_predict(train, query, features, objective="log"):
    model = HistGradientBoostingRegressor(
        loss="absolute_error", learning_rate=0.08, max_iter=115, max_leaf_nodes=17,
        min_samples_leaf=35, l2_regularization=1, random_state=10,
    )
    target = train.target
    if objective == "euros":
        target = np.expm1(train.log_value + train.target) / 1_000_000
    model.fit(train[features], target)
    prediction = model.predict(query[features])
    if objective == "euros":
        prediction = np.log1p(np.maximum(prediction, 0) * 1_000_000) - query.log_value.to_numpy()
    return prediction


def rolling_origin_split(cohort, endpoint, horizon):
    """Keep training outcome dates at or before the held-out forecast origin."""
    return cohort[cohort.endpoint.le(endpoint - horizon)], cohort[cohort.endpoint.eq(endpoint)]


def euro_errors(sample, prediction):
    actual = np.expm1(sample.log_value + sample.target)
    return np.abs(np.maximum(np.expm1(sample.log_value + prediction), 0) - actual)


def evaluate(panel, values):
    usable = panel[panel.position.isin(POSITIONS) & panel.age.between(15, 48)].copy()
    eligible = usable[usable.league.notna() & usable.freshness.le(365)].copy()
    latest_year = int(values.year.max())
    by_year = values.set_index(["player_id", "year"]).value
    today = usable[usable.year.eq(latest_year)].set_index("player_id", drop=False)
    core = ["log_value", "trend", "age", "position_num", "pre_peak", "post_peak", "freshness", "minutes"]
    basic_metrics = set(["progression", "recoveries", "tackles", "actions", "beaten", "saves", "shots_faced"])
    match_features = [pos+"_"+name for pos, metrics in METRICS.items() for name in metrics if name not in basic_metrics]
    all_features = [pos+"_"+name for pos, metrics in METRICS.items() for name in metrics]
    variants = {
        "Match metrics": (core + match_features, "log"),
        "Position metrics": (core + all_features, "log"),
        "Position metrics + club context": (core + all_features + list(EXTRA), "log"),
        "Position metrics in euros": (core + all_features, "euros"),
        "Position metrics and context in euros": (core + all_features + list(EXTRA), "euros"),
    }
    predictions = {}
    reports = []
    for horizon in range(1, 6):
        cohort = eligible.copy()
        cohort["endpoint"] = cohort.year + horizon
        keys = pd.MultiIndex.from_arrays([cohort.player_id, cohort.endpoint])
        cohort["target"] = np.log1p(by_year.reindex(keys).to_numpy()) - cohort.log_value
        cohort = cohort.dropna(subset=["target"])
        validation = []
        # For each held-out origin, training labels must already have been published.
        for endpoint in range(latest_year-2, latest_year+1):
            train, test = rolling_origin_split(cohort, endpoint, horizon)
            test = test.copy()
            if len(train) < 300 or test.empty:
                continue
            test["Flat value"] = 0.0
            test["Position age curve"] = baseline_age(train, test)
            for label, (features, objective) in variants.items():
                test[label] = fit_predict(train, test, features, objective)
            validation.append(test)
        cv = pd.concat(validation, ignore_index=True)
        selection = cv[cv.endpoint.lt(latest_year)]
        if selection.empty:
            raise ValueError("Earlier validation folds are required before evaluating the final year.")
        selected = min(
            (k for k in variants if k.startswith("Position metrics")),
            key=lambda k: np.mean(euro_errors(selection, selection[k])),
        )
        holdout = cv[cv.endpoint.eq(latest_year)]
        # Calibrate intervals without using the final evaluation outcomes.
        residuals = selection.target - selection[selected]
        low, high = np.quantile(residuals, [.1, .9])
        # Sparse players have fewer observations to support an individual estimate.
        sample_weight = np.where(today.minutes.fillna(0).ge(450), 1.0, 1.25)
        sample_weight *= np.where(today.freshness.gt(365), 1.2, 1.0)
        features, objective = variants[selected]
        delta = fit_predict(cohort, today, features, objective)
        forecast = today.log_value.to_numpy() + delta
        frame = pd.DataFrame({
            "value": np.expm1(forecast).clip(min=0),
            "low": np.expm1(forecast + min(low, 0) * sample_weight).clip(min=0),
            "high": np.expm1(forecast + max(high, 0) * sample_weight).clip(min=0),
        }, index=today.index)
        predictions[horizon] = frame
        errors = {
            k: int(np.mean(euro_errors(holdout, holdout[k])))
            for k in ["Flat value", "Position age curve", *variants]
        }
        coverage = np.mean((holdout.target >= holdout[selected] + low)
                           & (holdout.target <= holdout[selected] + high))
        reports.append({"year": horizon, "chosen": selected, "train": len(cohort),
                        "test": len(holdout), "mae": errors,
                        "selectionYears": sorted(int(y) for y in selection.endpoint.unique()),
                        "testYear": latest_year, "intervalCoverage": round(float(coverage), 4),
                        "validationMae": {k: int(np.mean(euro_errors(selection, selection[k])))
                                          for k in ["Flat value", "Position age curve", *variants]}})
        print("Year", horizon, selected, errors, flush=True)
    return today, predictions, reports


def write_site(path, roster, snapshot, valuation_log, today, forecasts, reports, profiles):
    results = []
    history = {pid: group for pid, group in valuation_log.groupby("player_id", sort=False)}
    model_year = int(today.year.max())
    for player in roster:
        pid = player.pop("tm")
        player["age"] = (
            int((pd.Timestamp(snapshot)-pd.Timestamp(player["birth"])).days / 365.2425)
            if player["birth"] and pd.notna(pd.to_datetime(player["birth"], errors="coerce")) else None
        )
        if pid is not None:
            profile = profiles.loc[pid]
            player["source"] = f"https://www.transfermarkt.com/touchline/profil/spieler/{pid}"
            player["pos"] = profile.position if profile.position in POSITIONS else player["pos"]
            player["role"] = profile.sub_position if isinstance(profile.sub_position, str) else None
        player["history"] = []
        if pid in history:
            group = history[pid]
            last = group.iloc[-1]
            recent = group[group.date.ge(pd.Timestamp(last.date) - pd.DateOffset(years=5))]
            player["history"] = [[day.date().isoformat(), int(value)] for day, value in zip(recent.date, recent.value)]
        player["forecast"] = []
        player["metrics"] = {}
        if pid in today.index:
            row = today.loc[pid]
            player["minutes"] = int(row.minutes) if pd.notna(row.minutes) else None
            for label in METRICS.get(player["pos"], {}):
                val = row.get(player["pos"]+"_"+label, np.nan)
                proxy = row.get(label+"_proxy", False)
                player["metrics"][label] = [round(float(val), 2), bool(proxy) if pd.notna(proxy) else False] if pd.notna(val) else None
            for horizon, frame in forecasts.items():
                point = frame.loc[pid]
                player["forecast"].append([f"{model_year+horizon}-06-30", *[round(x) for x in point]])
        results.append(player)
    output = {
        "snapshot": snapshot, "asOf": f"{model_year}-06-30",
        "valuationCutoff": valuation_log.date.max().date().isoformat(),
        "leagues": {k: v[0] for k, v in LEAGUES.items()}, "metrics": METRICS,
        "reports": reports, "players": results,
    }
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(".tmp")
    temp.write_text(json.dumps(output, ensure_ascii=False, allow_nan=False, separators=(",", ":")), encoding="utf-8")
    temp.replace(path)
    print(f"{len(results)} roster players, {sum(bool(p['forecast']) for p in results)} forecasts", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("data", type=Path, help="Folder created by fetch_data.py")
    parser.add_argument("--output", type=Path, default=Path(__file__).resolve().parent / "dist" / "players.json")
    args = parser.parse_args()
    profiles = csv(args.data, "players", ["player_id", "first_name", "last_name", "name",
                   "date_of_birth", "position", "sub_position", "current_club_name"]).set_index("player_id")
    profiles["date_of_birth"] = dates(profiles, "date_of_birth")
    index = defaultdict(set)
    for profile in profiles.dropna(subset=["date_of_birth"]).itertuples():
        name = str(profile.first_name) + " " + str(profile.last_name)
        aliases = {profile.name, name}
        if isinstance(profile.first_name, str) and isinstance(profile.last_name, str):
            aliases.add(profile.first_name[0] + ". " + profile.last_name)
        for alias in aliases:
            index[(normalized(alias), str(profile.date_of_birth.year))].add(int(profile.Index))
    identity = {key: next(iter(ids)) for key, ids in index.items() if len(ids) == 1}
    full_names = defaultdict(set)
    for row in profiles.dropna(subset=["date_of_birth", "name"]).itertuples():
        full_names[normalized(row.name)].add(int(row.Index))
        if isinstance(row.first_name, str) and isinstance(row.last_name, str):
            full_names[normalized(row.first_name + " " + row.last_name)].add(int(row.Index))
    by_name = {key: next(iter(ids)) for key, ids in full_names.items() if len(ids) == 1 and len(key) >= 5}
    snapshot, roster = load_roster(args.data, profiles, identity, by_name)
    print(f"Roster from {snapshot}: {len(roster)}, identity matches {sum(p['tm'] is not None for p in roster)}", flush=True)
    val = csv(args.data, "player_valuations", ["player_id", "date", "market_value_in_eur"]).rename(
        columns={"market_value_in_eur": "value"})
    val["date"] = dates(val, "date")
    val = val[val.value.gt(0) & val.date.notna()].sort_values("date")
    val["year"] = val.date.dt.year + val.date.dt.month.gt(6).astype(int)
    last_value = val.drop_duplicates(["player_id", "year"], keep="last")
    panel = build_panel(args.data, profiles, last_value, identity)
    print(f"Model panel: {len(panel)} player-years", flush=True)
    today, forecasts, reports = evaluate(panel, last_value)
    write_site(args.output, roster, snapshot, val, today, forecasts, reports, profiles)


if __name__ == "__main__":
    main()
