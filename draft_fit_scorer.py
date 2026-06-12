import argparse
import csv
import math
import re
from pathlib import Path

import config


def parse_float(value):
    if value is None:
        return None
    text = str(value).strip()
    if text == "":
        return None
    try:
        number = float(text)
    except ValueError:
        return None
    if math.isnan(number):
        return None
    return number


def clamp(value, low=config.SCORE_MIN, high=config.SCORE_MAX):
    return max(low, min(high, value))


def normalize_metric(value, metric_name):
    bounds = config.METRIC_BOUNDS.get(metric_name)
    if value is None or bounds is None:
        return config.MISSING_SCORE

    low = bounds["low"]
    high = bounds["high"]
    if high == low:
        return config.MISSING_SCORE

    ratio = (value - low) / (high - low)
    ratio = clamp(ratio, 0.0, 1.0)
    if not bounds.get("higher_is_better", True):
        ratio = 1.0 - ratio
    return ratio * 100.0


def parse_inches(value):
    if value is None:
        return None
    text = str(value).strip()
    if not text:
        return None

    feet_inches = re.match(r"^(\d+)\s*[-']\s*(\d+(?:\.\d+)?)", text)
    if feet_inches:
        return float(feet_inches.group(1)) * 12.0 + float(feet_inches.group(2))

    number = parse_float(text)
    return number


def read_csv(path):
    with Path(path).open("r", encoding="utf-8-sig", newline="") as file:
        return list(csv.DictReader(file))


def write_csv(path, rows, fieldnames):
    output_path = Path(path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", encoding="utf-8-sig", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def weighted_average(items):
    total_weight = 0.0
    total = 0.0
    for score, weight in items:
        total += score * weight
        total_weight += weight
    if total_weight == 0:
        return config.MISSING_SCORE
    return total / total_weight


def clean_key(value):
    return str(value or "").strip().lower()


def get_position(row):
    position = str(row.get(config.PLAYER_POSITION_COLUMN, "")).strip()
    return position if position in config.POSITION_BUCKETS else "G-F"


def draft_class_score(row):
    key = clean_key(row.get("draft_class"))
    return config.DRAFT_CLASS_SCORES.get(key, config.MISSING_SCORE)


def program_context_score(row):
    program = str(row.get("college_league", "")).strip()
    return config.PROGRAM_CONTEXT_SCORES.get(program, config.DEFAULT_PROGRAM_CONTEXT_SCORE)


def position_scarcity_score(row):
    return config.POSITION_SCARCITY_SCORES.get(get_position(row), config.MISSING_SCORE)


def normalized_metric_score(row, metric_name):
    if metric_name == "height_inches":
        return normalize_metric(parse_inches(row.get("profile_height")), metric_name)
    if metric_name == "wingspan_inches":
        return normalize_metric(parse_inches(row.get("wingspan")), metric_name)
    if metric_name == "draft_class_score":
        return draft_class_score(row)
    if metric_name == "program_context_score":
        return program_context_score(row)
    if metric_name == "position_scarcity_score":
        return position_scarcity_score(row)
    if metric_name == "ws_per_game":
        ws = parse_float(row.get("ws"))
        games = parse_float(row.get("games_played"))
        value = None if not ws or not games else ws / games
        return normalize_metric(value, metric_name)

    return normalize_metric(parse_float(row.get(metric_name)), metric_name)


def score_player_dimensions(row):
    scores = {}
    for dimension, metrics in config.PLAYER_DIMENSION_METRICS.items():
        scores[dimension] = weighted_average(
            (normalized_metric_score(row, item["metric"]), item["weight"])
            for item in metrics
        )
    return scores


def score_components(dimension_scores):
    components = dict(dimension_scores)
    for name, formula in config.PLAYER_PROFILE_FORMULAS.items():
        components[name] = weighted_average(
            (dimension_scores.get(metric, config.MISSING_SCORE), weight)
            for metric, weight in formula.items()
        )
    return components


def score_by_formula(components, formula):
    return weighted_average(
        (components.get(metric, config.MISSING_SCORE), weight)
        for metric, weight in formula.items()
    )


def get_score_value(row, column_name):
    value = parse_float(row.get(column_name))
    if value is None:
        return None
    return clamp(value)


def direct_team_score(row, dimension):
    column = config.TEAM_DIRECT_SCORE_COLUMNS.get(dimension)
    if not column:
        return None
    return get_score_value(row, column)


def score_record_stage(team_row, components):
    direct = direct_team_score(team_row, "record_stage")
    if direct is not None:
        return direct

    stage = clean_key(team_row.get(config.TEAM_STAGE_COLUMN)) or "balanced"
    formula = config.TEAM_STAGE_PROFILES.get(stage, config.TEAM_STAGE_PROFILES["balanced"])
    return score_by_formula(components, formula)


def score_roster_gap(team_row, player_row):
    direct = direct_team_score(team_row, "roster_gap")
    if direct is not None:
        return direct

    buckets = config.POSITION_BUCKETS.get(get_position(player_row), config.POSITION_BUCKETS["G-F"])
    scores = []
    for bucket, weight in buckets.items():
        column = config.TEAM_NEED_COLUMNS[bucket]
        need_score = get_score_value(team_row, column)
        scores.append(((need_score if need_score is not None else config.MISSING_SCORE), weight))
    return weighted_average(scores)


def score_core_age(team_row, components):
    direct = direct_team_score(team_row, "core_player_age")
    if direct is not None:
        return direct

    core_age = parse_float(team_row.get(config.CORE_AVG_AGE_COLUMN))
    if core_age is None:
        return score_by_formula(components, config.CORE_AGE_PROFILE_FORMULAS["unknown"])
    if core_age <= config.CORE_AGE["young_threshold"]:
        return score_by_formula(components, config.CORE_AGE_PROFILE_FORMULAS["young"])
    if core_age >= config.CORE_AGE["old_threshold"]:
        return score_by_formula(components, config.CORE_AGE_PROFILE_FORMULAS["old"])
    return score_by_formula(components, config.CORE_AGE_PROFILE_FORMULAS["middle"])


def score_contract_salary(team_row, components):
    direct = direct_team_score(team_row, "contract_salary")
    if direct is not None:
        return direct

    pressure = get_score_value(team_row, config.SALARY_PRESSURE_COLUMN)
    if pressure is None:
        pressure = config.MISSING_SCORE
    rookie_value = score_by_formula(components, config.CONTRACT_SALARY_FORMULAS["rookie_value"])
    roster_ready_value = score_by_formula(components, config.CONTRACT_SALARY_FORMULAS["roster_ready_value"])
    pressure_ratio = pressure / 100.0
    return rookie_value * pressure_ratio + roster_ready_value * (1.0 - pressure_ratio)


def score_injury_context(team_row, player_row, components):
    direct = direct_team_score(team_row, "injury_context")
    if direct is not None:
        return direct

    buckets = config.POSITION_BUCKETS.get(get_position(player_row), config.POSITION_BUCKETS["G-F"])
    position_need = weighted_average(
        (
            get_score_value(team_row, config.TEAM_INJURY_NEED_COLUMNS[bucket])
            if get_score_value(team_row, config.TEAM_INJURY_NEED_COLUMNS[bucket]) is not None
            else config.MISSING_SCORE,
            weight,
        )
        for bucket, weight in buckets.items()
    )
    availability = score_by_formula(components, config.INJURY_AVAILABILITY_FORMULA)
    return weighted_average([
        (position_need, config.INJURY_CONTEXT_WEIGHTS["position_need"]),
        (availability, config.INJURY_CONTEXT_WEIGHTS["availability"]),
    ])


def score_front_office_preference(team_row, components):
    direct = direct_team_score(team_row, "front_office_preference")
    if direct is not None:
        return direct

    preference = clean_key(team_row.get(config.FRONT_OFFICE_PREFERENCE_COLUMN)) or "balanced"
    formula = config.PREFERENCE_COMPONENTS.get(preference, config.PREFERENCE_COMPONENTS["balanced"])
    return score_by_formula(components, formula)


def score_coach_system(team_row, components):
    direct = direct_team_score(team_row, "coach_system")
    if direct is not None:
        return direct

    system = clean_key(team_row.get(config.COACH_SYSTEM_COLUMN)) or "balanced"
    formula = config.COACH_SYSTEM_COMPONENTS.get(system, config.COACH_SYSTEM_COMPONENTS["balanced"])
    return score_by_formula(components, formula)


def score_historical_draft_behavior(team_row, components):
    direct = direct_team_score(team_row, "historical_draft_behavior")
    if direct is not None:
        return direct

    preference = clean_key(team_row.get(config.HISTORY_PREFERENCE_COLUMN)) or "balanced"
    formula = config.PREFERENCE_COMPONENTS.get(preference, config.PREFERENCE_COMPONENTS["balanced"])
    return score_by_formula(components, formula)


def score_team_dimensions(team_row, player_row, components):
    return {
        "record_stage": score_record_stage(team_row, components),
        "roster_gap": score_roster_gap(team_row, player_row),
        "core_player_age": score_core_age(team_row, components),
        "contract_salary": score_contract_salary(team_row, components),
        "injury_context": score_injury_context(team_row, player_row, components),
        "front_office_preference": score_front_office_preference(team_row, components),
        "coach_system": score_coach_system(team_row, components),
        "historical_draft_behavior": score_historical_draft_behavior(team_row, components),
    }


def final_fit_score(player_scores, team_scores):
    total = 0.0
    for dimension, weight in config.PLAYER_DIMENSION_WEIGHTS.items():
        total += player_scores.get(dimension, config.MISSING_SCORE) * weight
    for dimension, weight in config.TEAM_DIMENSION_WEIGHTS.items():
        total += team_scores.get(dimension, config.MISSING_SCORE) * weight
    return total / config.TOTAL_WEIGHT


def build_fit_matrix(players, teams):
    prepared_players = []
    for row in players:
        player_scores = score_player_dimensions(row)
        prepared_players.append(
            {
                "row": row,
                "name": row.get(config.PLAYER_NAME_COLUMN, "").strip(),
                "dimension_scores": player_scores,
                "components": score_components(player_scores),
            }
        )

    team_names = [team.get(config.TEAM_NAME_COLUMN, "").strip() for team in teams]
    matrix_rows = []
    for player in prepared_players:
        output_row = {config.PLAYER_NAME_COLUMN: player["name"]}
        for team_row, team_name in zip(teams, team_names):
            team_scores = score_team_dimensions(team_row, player["row"], player["components"])
            score = final_fit_score(player["dimension_scores"], team_scores)
            output_row[team_name] = f"{score:.{config.OUTPUT_DECIMALS}f}"
        matrix_rows.append(output_row)
    return matrix_rows, [config.PLAYER_NAME_COLUMN] + team_names


def main():
    parser = argparse.ArgumentParser(description="纯离线 NBA 选秀球员-球队双向评分系统")
    parser.add_argument("--players", default=str(config.DEFAULT_PLAYERS_CSV), help="本地球员 CSV 路径")
    parser.add_argument("--teams", default=str(config.DEFAULT_TEAMS_CSV), help="本地球队 CSV 路径")
    parser.add_argument("--output", default=str(config.DEFAULT_OUTPUT_CSV), help="输出匹配度矩阵 CSV 路径")
    args = parser.parse_args()

    players = read_csv(args.players)
    teams = read_csv(args.teams)
    if not players:
        raise SystemExit("球员 CSV 为空。")
    if not teams:
        raise SystemExit("球队 CSV 为空。")

    rows, fieldnames = build_fit_matrix(players, teams)
    write_csv(args.output, rows, fieldnames)
    print(f"Wrote {len(rows)} players x {len(teams)} teams matrix to {Path(args.output).resolve()}")


if __name__ == "__main__":
    main()
