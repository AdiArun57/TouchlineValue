"""Download the free source files used to build Touchline Value."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import shutil
from urllib.request import Request, urlopen

ARCHIVE = "https://pub-e682421888d945d684bcae8890b0ec20.r2.dev/data/"
WORLDFOOTBALL = "https://github.com/JaseZiv/worldfootballR_data/releases/download/fb_big5_advanced_season_stats/"
SQUADS = "https://github.com/fm-devlab/11footy-dataset/releases/download/11footy-2026-11-10/"
FILES = {
    **{f"{name}.csv.gz": ARCHIVE + f"{name}.csv.gz" for name in (
        "players", "player_valuations", "games", "appearances", "game_lineups",
    )},
    **{f"big5_player_{name}.rds": WORLDFOOTBALL + f"big5_player_{name}.rds" for name in (
        "defense", "passing", "misc", "keepers",
    )},
    **{f"{name}.csv.zip": SQUADS + f"{name}.csv.zip" for name in (
        "players", "england.premier-league", "spain.la-liga", "germany.bundesliga",
        "italy.serie-a", "france.ligue-1",
    )},
    "mapping.csv": "https://raw.githubusercontent.com/JaseZiv/worldfootballR_data/master/raw-data/fbref-tm-player-mapping/output/fbref_to_tm_mapping.csv",
    "player_seasons.csv": "https://raw.githubusercontent.com/m-mahadi/top5-football-dataset/master/data/master/player_seasons.csv",
}


def fetch(directory, name, url):
    path = directory / name
    if path.exists() and path.stat().st_size:
        return
    partial = path.with_name(path.name + ".part")
    for attempt in range(3):
        try:
            with urlopen(Request(url, headers={"User-Agent": "TouchlineValue/1.0"}), timeout=90) as response:
                with partial.open("wb") as output:
                    shutil.copyfileobj(response, output)
                length = response.headers.get("Content-Length")
                if length and partial.stat().st_size != int(length):
                    raise OSError(f"Incomplete download for {name}")
            partial.replace(path)
            print(name, flush=True)
            return
        except OSError:
            if attempt == 2:
                raise


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    args = parser.parse_args()
    args.directory.mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(max_workers=4) as executor:
        jobs = [executor.submit(fetch, args.directory, n, u) for n, u in FILES.items()]
        for job in jobs:
            job.result()


if __name__ == "__main__":
    main()
