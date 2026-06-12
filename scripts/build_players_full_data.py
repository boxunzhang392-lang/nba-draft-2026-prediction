import json
import math
import re
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

import pandas as pd


OUT_PATH = Path("data/2025/players_full_data.csv")
RAW_DIR = Path("data/2025/raw")

PROSPECTS_URL = "https://www.nba.com/draft/2025/prospects"
ANTHRO_URL = "https://www.nba.com/stats/draft/combine-anthro?season=2025-26"
AGILITY_URL = "https://www.nba.com/stats/draft/combine-strength-agility?season=2025-26"
NCAA_URL = "https://www.ncaa.com/stats/basketball-men/d1/player/2024-25"
SPORTS_REF_URL = "https://www.sports-reference.com/cbb/seasons/2025.html"
BARTTORVIK_URL = "https://barttorvik.com/getadvstats.php?year=2025&csv=1"
BARTTORVIK_LOCAL = RAW_DIR / "barttorvik_2025_players.csv"

NBA_STATS_BASE = "https://stats.nba.com/stats/"

HTML_HEADERS = [
    ("User-Agent", "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36"),
    ("Accept", "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8"),
    ("Accept-Language", "en-US,en;q=0.9"),
    ("Connection", "close"),
]

NBA_API_HEADERS = [
    ("User-Agent", "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36"),
    ("Accept", "application/json, text/plain, */*"),
    ("Accept-Language", "en-US,en;q=0.9"),
    ("Origin", "https://www.nba.com"),
    ("Referer", "https://www.nba.com/"),
    ("x-nba-stats-origin", "stats"),
    ("x-nba-stats-token", "true"),
    ("Connection", "close"),
]


def fetch_text(url, headers=HTML_HEADERS, timeout=90):
    opener = urllib.request.build_opener()
    opener.addheaders = headers
    last_exc = None
    for attempt in range(5):
        try:
            with opener.open(url, timeout=timeout) as response:
                raw = response.read()
                encoding = response.headers.get_content_charset() or "utf-8"
                return raw.decode(encoding, "ignore")
        except urllib.error.HTTPError as exc:
            return exc.read().decode("utf-8", "ignore")
        except Exception as exc:
            last_exc = exc
            time.sleep(2 + attempt)
    raise last_exc


def fetch_json(url, params=None, referer=None):
    if params:
        url = url + "?" + urllib.parse.urlencode(params)
    headers = NBA_API_HEADERS.copy()
    if referer:
        headers = [(k, referer if k.lower() == "referer" else v) for k, v in headers]
    text = fetch_text(url, headers=headers, timeout=15)
    return json.loads(text)


def save_raw(name, text):
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    (RAW_DIR / name).write_text(text, encoding="utf-8")


def normalize_empty(value):
    if value is None:
        return pd.NA
    if isinstance(value, float) and math.isnan(value):
        return pd.NA
    if isinstance(value, str):
        cleaned = value.strip()
        if cleaned in {"", "-", "N/A", "NA", "n/a"}:
            return pd.NA
        return cleaned
    return value


def extract_next_json(html):
    match = re.search(r'<script id="__NEXT_DATA__" type="application/json">(.*?)</script>', html)
    if not match:
        return {}
    return json.loads(match.group(1))


def height_obj_to_text(value):
    if isinstance(value, dict):
        return value.get("feetAndInches") or value.get("feet_and_inches") or value.get("inchesOnly")
    return value


def build_prospects():
    cached = RAW_DIR / "prospects.html"
    html = cached.read_text(encoding="utf-8") if cached.exists() else fetch_text(PROSPECTS_URL)
    save_raw("prospects.html", html)
    data = extract_next_json(html)
    save_raw("prospects_next.json", json.dumps(data, ensure_ascii=False, indent=2))
    prospects = data["props"]["pageProps"]["page"]["prospects"]
    rows = []
    for item in prospects:
        rows.append(
            {
                "player": item.get("displayName"),
                "profile_position": item.get("position"),
                "birth_date": item.get("birthday"),
                "age": item.get("age"),
                "college_league": item.get("school"),
                "nationality": item.get("country"),
                "profile_height": height_obj_to_text(item.get("height")),
                "profile_weight": item.get("weightLbs"),
                "draft_class": item.get("status"),
            }
        )
    return pd.DataFrame(rows)


def stats_result_to_df(data):
    result_sets = data.get("resultSets") or data.get("resultSet") or []
    if isinstance(result_sets, dict):
        result_sets = [result_sets]
    if not result_sets:
        return pd.DataFrame()
    result = result_sets[0]
    headers = result.get("headers") or result.get("Headers")
    rows = result.get("rowSet") or result.get("rows") or result.get("RowSet") or []
    return pd.DataFrame(rows, columns=headers)


def build_nba_stats(endpoint, page_url, out_name):
    cached = RAW_DIR / out_name
    if cached.exists():
        try:
            return stats_result_to_df(json.loads(cached.read_text(encoding="utf-8")))
        except Exception:
            pass

    page_html = fetch_text(page_url, timeout=30)
    save_raw(out_name.replace(".json", ".html"), page_html)
    params_to_try = [{"LeagueID": "00", "SeasonYear": "2025-26"}]
    last_exc = None
    for params in params_to_try:
        try:
            data = fetch_json(NBA_STATS_BASE + endpoint, params=params, referer=page_url)
            save_raw(out_name, json.dumps(data, ensure_ascii=False, indent=2))
            df = stats_result_to_df(data)
            if not df.empty:
                return df
        except Exception as exc:
            last_exc = exc
            time.sleep(3)
    raise last_exc if last_exc else RuntimeError(f"No data for {endpoint}")


def first_existing(df, *names):
    for name in names:
        if name in df.columns:
            return df[name]
    return pd.Series([pd.NA] * len(df), index=df.index)


def build_anthro():
    try:
        raw_path = RAW_DIR / "anthro_api.json"
        raw = stats_result_to_df(json.loads(raw_path.read_text(encoding="utf-8"))) if raw_path.exists() else pd.DataFrame()
    except Exception:
        raw = pd.DataFrame()
    if raw.empty:
        return pd.DataFrame(columns=["player", "anthro_position", "height_without_shoes", "height_with_shoes", "anthro_weight", "wingspan", "standing_reach", "hand_length", "hand_width", "body_fat_pct"])
    return pd.DataFrame(
        {
            "player": first_existing(raw, "PLAYER_NAME", "PLAYER"),
            "anthro_position": first_existing(raw, "POSITION", "POS"),
            "height_without_shoes": first_existing(raw, "HEIGHT_WO_SHOES_FT_IN", "HEIGHT_WITHOUT_SHOES"),
            "height_with_shoes": first_existing(raw, "HEIGHT_W_SHOES_FT_IN", "HEIGHT_WITH_SHOES"),
            "anthro_weight": first_existing(raw, "WEIGHT"),
            "wingspan": first_existing(raw, "WINGSPAN_FT_IN", "WINGSPAN"),
            "standing_reach": first_existing(raw, "STANDING_REACH_FT_IN", "STANDING_REACH"),
            "hand_length": first_existing(raw, "HAND_LENGTH"),
            "hand_width": first_existing(raw, "HAND_WIDTH"),
            "body_fat_pct": first_existing(raw, "BODY_FAT_PCT", "BODY_FAT"),
        }
    )


def build_agility():
    try:
        raw_path = RAW_DIR / "agility_api.json"
        raw = stats_result_to_df(json.loads(raw_path.read_text(encoding="utf-8"))) if raw_path.exists() else pd.DataFrame()
    except Exception:
        raw = pd.DataFrame()
    if raw.empty:
        return pd.DataFrame(columns=["player", "agility_position", "lane_agility_time", "shuttle_run_time", "three_quarter_sprint_time", "standing_vertical_leap", "max_vertical_leap", "bench_press_reps"])
    return pd.DataFrame(
        {
            "player": first_existing(raw, "PLAYER_NAME", "PLAYER"),
            "agility_position": first_existing(raw, "POSITION", "POS"),
            "lane_agility_time": first_existing(raw, "LANE_AGILITY_TIME"),
            "shuttle_run_time": first_existing(raw, "SHUTTLE_RUN"),
            "three_quarter_sprint_time": first_existing(raw, "THREE_QUARTER_SPRINT"),
            "standing_vertical_leap": first_existing(raw, "STANDING_VERTICAL_LEAP"),
            "max_vertical_leap": first_existing(raw, "MAX_VERTICAL_LEAP"),
            "bench_press_reps": first_existing(raw, "BENCH_PRESS"),
        }
    )


TORVIK_COLUMNS = [
    "player",
    "team",
    "conference",
    "games_played",
    "minutes_pct",
    "offensive_rating",
    "usage_pct",
    "effective_field_goal_pct",
    "true_shooting_pct",
    "offensive_rebound_pct",
    "defensive_rebound_pct",
    "assist_pct",
    "turnover_pct",
    "free_throws_made",
    "free_throws_attempted",
    "free_throw_pct",
    "two_pointers_made",
    "two_pointers_attempted",
    "two_point_pct",
    "three_pointers_made",
    "three_pointers_attempted",
    "three_point_pct",
    "block_pct",
    "steal_pct",
    "free_throw_rate",
    "class_year",
    "height",
    "jersey_number",
    "porpag",
    "adjoe",
    "pfr",
    "season",
    "player_id",
    "hometown",
    "recruiting_rank",
    "unknown_35",
    "rim_made",
    "rim_attempted",
    "mid_made",
    "mid_attempted",
    "rim_pct",
    "mid_pct",
    "dunks_made",
    "dunks_attempted",
    "dunk_pct",
    "unknown_45",
    "defensive_rating",
    "adjusted_defensive_rating",
    "dporpag",
    "stops",
    "bpm",
    "obpm",
    "dbpm",
    "gbpm",
    "minutes_per_game",
    "offensive_bpm_2",
    "defensive_bpm_2",
    "offensive_rebounds_per_game",
    "defensive_rebounds_per_game",
    "rebounds_per_game",
    "assists_per_game",
    "steals_per_game",
    "blocks_per_game",
    "points_per_game",
    "role",
    "wins_above_replacement",
    "birth_date",
]


def load_torvik_2025():
    if not BARTTORVIK_LOCAL.exists() or BARTTORVIK_LOCAL.stat().st_size < 100_000:
        text = fetch_text(
            BARTTORVIK_URL,
            headers=[
                ("User-Agent", "Mozilla/5.0"),
                ("Accept", "text/csv,*/*"),
                ("Referer", "https://barttorvik.com/"),
            ],
            timeout=90,
        )
        save_raw(BARTTORVIK_LOCAL.name, text)
    df = pd.read_csv(BARTTORVIK_LOCAL, header=None, names=TORVIK_COLUMNS)
    return df


def build_empty_ncaa(players):
    return pd.DataFrame(
        {
            "player": players,
            "games_played": pd.NA,
            "points_per_game": pd.NA,
            "rebounds_per_game": pd.NA,
            "assists_per_game": pd.NA,
            "steals_per_game": pd.NA,
            "blocks_per_game": pd.NA,
            "field_goal_pct": pd.NA,
            "three_point_pct": pd.NA,
            "free_throw_pct": pd.NA,
        }
    )


def build_empty_advanced(players):
    return pd.DataFrame(
        {
            "player": players,
            "per": pd.NA,
            "ws": pd.NA,
            "obpm": pd.NA,
            "dbpm": pd.NA,
            "true_shooting_pct": pd.NA,
            "usage_pct": pd.NA,
            "assist_pct": pd.NA,
            "turnover_pct": pd.NA,
            "steal_pct": pd.NA,
            "block_pct": pd.NA,
        }
    )


def build_ncaa(players):
    table = load_torvik_2025()
    out = pd.DataFrame({"player": table["player"]})
    out["games_played"] = table["games_played"]
    out["points_per_game"] = table["points_per_game"]
    out["rebounds_per_game"] = table["rebounds_per_game"]
    out["assists_per_game"] = table["assists_per_game"]
    out["steals_per_game"] = table["steals_per_game"]
    out["blocks_per_game"] = table["blocks_per_game"]
    fgm = table["two_pointers_made"] + table["three_pointers_made"]
    fga = table["two_pointers_attempted"] + table["three_pointers_attempted"]
    out["field_goal_pct"] = fgm / fga
    out["three_point_pct"] = table["three_point_pct"]
    out["free_throw_pct"] = table["free_throw_pct"]
    return out


def build_advanced(players):
    table = load_torvik_2025()
    out = pd.DataFrame({"player": table["player"]})
    out["per"] = pd.NA
    out["ws"] = table["wins_above_replacement"]
    out["obpm"] = table["obpm"]
    out["dbpm"] = table["dbpm"]
    out["true_shooting_pct"] = table["true_shooting_pct"] / 100
    out["usage_pct"] = table["usage_pct"] / 100
    out["assist_pct"] = table["assist_pct"] / 100
    out["turnover_pct"] = table["turnover_pct"] / 100
    out["steal_pct"] = table["steal_pct"] / 100
    out["block_pct"] = table["block_pct"] / 100
    return out


def clean_and_type(df):
    df = df.map(normalize_empty).replace({pd.NA: pd.NA})
    numeric_cols = [c for c in df.columns if c not in {"player", "profile_position", "anthro_position", "agility_position", "birth_date", "college_league", "nationality", "profile_height", "draft_class", "height_without_shoes", "height_with_shoes", "wingspan", "standing_reach"}]
    for col in numeric_cols:
        df[col] = pd.to_numeric(df[col], errors="coerce").astype(float)
    string_cols = [c for c in df.columns if c not in numeric_cols]
    for col in string_cols:
        df[col] = df[col].astype("string")
        df.loc[df[col].isin(["", "-", "N/A", "NA"]), col] = pd.NA
    return df


def main():
    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    prospects = build_prospects()
    players = prospects["player"]
    frames = [build_anthro(), build_agility(), build_ncaa(players), build_advanced(players)]
    df = prospects.copy()
    for frame in frames:
        frame = frame.drop_duplicates(subset=["player"])
        df = df.merge(frame, on="player", how="left")
    df = clean_and_type(df)
    df.to_csv(OUT_PATH, index=False, encoding="utf-8-sig")
    print(f"saved={OUT_PATH}")
    print(f"rows={len(df)}")
    print(f"columns={len(df.columns)}")
    print("missing_values:")
    print(df.isna().sum().to_string())


if __name__ == "__main__":
    main()
