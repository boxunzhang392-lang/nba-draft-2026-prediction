from pathlib import Path


BASE_DIR = Path(__file__).resolve().parent

DEFAULT_PLAYERS_CSV = BASE_DIR / "data" / "2025" / "players_full_data.csv"
DEFAULT_TEAMS_CSV = BASE_DIR / "data" / "2025" / "teams_template.csv"
DEFAULT_OUTPUT_CSV = BASE_DIR / "outputs" / "player_team_fit_matrix.csv"

MISSING_SCORE = 50.0
SCORE_MIN = 0.0
SCORE_MAX = 100.0
OUTPUT_DECIMALS = 2

# 权重严格保留用户给定值。总和为 105，因此最终分数会除以 105，输出 0-100。
PLAYER_DIMENSION_WEIGHTS = {
    "age_development_curve": 10,
    "physical_athleticism": 15,
    "offensive_production": 15,
    "shooting_ability": 12,
    "handling_playmaking": 10,
    "defensive_value": 8,
    "league_context_adjustment": 8,
    "risk_scarcity": 7,
}

TEAM_DIMENSION_WEIGHTS = {
    "record_stage": 3,
    "roster_gap": 5,
    "core_player_age": 2,
    "contract_salary": 2,
    "injury_context": 2,
    "front_office_preference": 3,
    "coach_system": 2,
    "historical_draft_behavior": 1,
}

TOTAL_WEIGHT = sum(PLAYER_DIMENSION_WEIGHTS.values()) + sum(TEAM_DIMENSION_WEIGHTS.values())

PLAYER_NAME_COLUMN = "player"
PLAYER_POSITION_COLUMN = "profile_position"
TEAM_NAME_COLUMN = "team"

# 所有连续字段都被归一化为 0-100。higher_is_better=False 表示数值越低越好。
METRIC_BOUNDS = {
    "age": {"low": 18.0, "high": 24.0, "higher_is_better": False},
    "height_inches": {"low": 72.0, "high": 84.0, "higher_is_better": True},
    "profile_weight": {"low": 175.0, "high": 245.0, "higher_is_better": True},
    "wingspan_inches": {"low": 74.0, "high": 90.0, "higher_is_better": True},
    "standing_vertical_leap": {"low": 24.0, "high": 38.0, "higher_is_better": True},
    "max_vertical_leap": {"low": 30.0, "high": 45.0, "higher_is_better": True},
    "lane_agility_time": {"low": 10.0, "high": 12.5, "higher_is_better": False},
    "three_quarter_sprint_time": {"low": 3.0, "high": 3.5, "higher_is_better": False},
    "games_played": {"low": 8.0, "high": 36.0, "higher_is_better": True},
    "points_per_game": {"low": 5.0, "high": 25.0, "higher_is_better": True},
    "rebounds_per_game": {"low": 2.0, "high": 12.0, "higher_is_better": True},
    "assists_per_game": {"low": 0.5, "high": 7.0, "higher_is_better": True},
    "steals_per_game": {"low": 0.2, "high": 2.2, "higher_is_better": True},
    "blocks_per_game": {"low": 0.1, "high": 3.0, "higher_is_better": True},
    "field_goal_pct": {"low": 0.38, "high": 0.62, "higher_is_better": True},
    "three_point_pct": {"low": 0.25, "high": 0.44, "higher_is_better": True},
    "free_throw_pct": {"low": 0.55, "high": 0.92, "higher_is_better": True},
    "true_shooting_pct": {"low": 0.48, "high": 0.68, "higher_is_better": True},
    "usage_pct": {"low": 0.12, "high": 0.32, "higher_is_better": True},
    "assist_pct": {"low": 0.05, "high": 0.38, "higher_is_better": True},
    "turnover_pct": {"low": 0.08, "high": 0.22, "higher_is_better": False},
    "steal_pct": {"low": 0.008, "high": 0.04, "higher_is_better": True},
    "block_pct": {"low": 0.006, "high": 0.09, "higher_is_better": True},
    "obpm": {"low": -2.0, "high": 8.0, "higher_is_better": True},
    "dbpm": {"low": -2.0, "high": 6.0, "higher_is_better": True},
    "ws_per_game": {"low": 0.0, "high": 0.3, "higher_is_better": True},
}

DRAFT_CLASS_SCORES = {
    "freshman": 100,
    "sophomore": 82,
    "junior": 68,
    "senior": 55,
    "international": 76,
    "g league": 72,
    "overtime elite": 72,
}

POSITION_BUCKETS = {
    "G": {"guard": 1.0, "wing": 0.0, "big": 0.0},
    "G-F": {"guard": 0.45, "wing": 0.55, "big": 0.0},
    "F": {"guard": 0.0, "wing": 1.0, "big": 0.0},
    "F-C": {"guard": 0.0, "wing": 0.45, "big": 0.55},
    "C": {"guard": 0.0, "wing": 0.0, "big": 1.0},
}

POSITION_SCARCITY_SCORES = {
    "G": 58,
    "G-F": 78,
    "F": 68,
    "F-C": 82,
    "C": 62,
}

DEFAULT_PROGRAM_CONTEXT_SCORE = 62
PROGRAM_CONTEXT_SCORES = {
    "Duke": 88,
    "Kentucky": 88,
    "North Carolina": 86,
    "Kansas": 86,
    "UConn": 86,
    "Arkansas": 82,
    "Alabama": 82,
    "Baylor": 82,
    "Arizona": 82,
    "Michigan State": 80,
    "Tennessee": 80,
    "Texas": 78,
    "UCLA": 78,
    "Gonzaga": 78,
    "Rutgers": 72,
    "Georgia": 72,
    "Colorado State": 66,
    "Washington State": 66,
}

# 球员八个维度内部的字段权重。权重只决定维度内部组成，不改变上方总权重。
PLAYER_DIMENSION_METRICS = {
    "age_development_curve": [
        {"metric": "age", "weight": 0.75},
        {"metric": "draft_class_score", "weight": 0.25},
    ],
    "physical_athleticism": [
        {"metric": "height_inches", "weight": 0.25},
        {"metric": "profile_weight", "weight": 0.12},
        {"metric": "wingspan_inches", "weight": 0.22},
        {"metric": "max_vertical_leap", "weight": 0.18},
        {"metric": "lane_agility_time", "weight": 0.12},
        {"metric": "three_quarter_sprint_time", "weight": 0.11},
    ],
    "offensive_production": [
        {"metric": "points_per_game", "weight": 0.30},
        {"metric": "true_shooting_pct", "weight": 0.22},
        {"metric": "usage_pct", "weight": 0.14},
        {"metric": "obpm", "weight": 0.20},
        {"metric": "ws_per_game", "weight": 0.14},
    ],
    "shooting_ability": [
        {"metric": "three_point_pct", "weight": 0.35},
        {"metric": "free_throw_pct", "weight": 0.25},
        {"metric": "field_goal_pct", "weight": 0.15},
        {"metric": "true_shooting_pct", "weight": 0.25},
    ],
    "handling_playmaking": [
        {"metric": "assists_per_game", "weight": 0.32},
        {"metric": "assist_pct", "weight": 0.34},
        {"metric": "turnover_pct", "weight": 0.22},
        {"metric": "usage_pct", "weight": 0.12},
    ],
    "defensive_value": [
        {"metric": "steals_per_game", "weight": 0.18},
        {"metric": "blocks_per_game", "weight": 0.16},
        {"metric": "steal_pct", "weight": 0.20},
        {"metric": "block_pct", "weight": 0.20},
        {"metric": "dbpm", "weight": 0.26},
    ],
    "league_context_adjustment": [
        {"metric": "games_played", "weight": 0.25},
        {"metric": "program_context_score", "weight": 0.45},
        {"metric": "draft_class_score", "weight": 0.30},
    ],
    "risk_scarcity": [
        {"metric": "games_played", "weight": 0.22},
        {"metric": "turnover_pct", "weight": 0.18},
        {"metric": "age", "weight": 0.20},
        {"metric": "position_scarcity_score", "weight": 0.40},
    ],
}

TEAM_DIRECT_SCORE_COLUMNS = {
    "record_stage": "record_stage_score",
    "roster_gap": "roster_gap_score",
    "core_player_age": "core_player_age_score",
    "contract_salary": "contract_salary_score",
    "injury_context": "injury_context_score",
    "front_office_preference": "front_office_preference_score",
    "coach_system": "coach_system_score",
    "historical_draft_behavior": "historical_draft_behavior_score",
}

TEAM_NEED_COLUMNS = {
    "guard": "needs_guard",
    "wing": "needs_wing",
    "big": "needs_big",
}

TEAM_INJURY_NEED_COLUMNS = {
    "guard": "injury_guard",
    "wing": "injury_wing",
    "big": "injury_big",
}

TEAM_STAGE_PROFILES = {
    "rebuild": {"upside": 0.75, "readiness": 0.25},
    "retool": {"upside": 0.55, "readiness": 0.45},
    "playoff": {"upside": 0.35, "readiness": 0.65},
    "contender": {"upside": 0.20, "readiness": 0.80},
    "balanced": {"upside": 0.50, "readiness": 0.50},
}

CORE_AGE = {
    "young_threshold": 25.0,
    "old_threshold": 30.0,
}

CORE_AGE_PROFILE_FORMULAS = {
    "young": {"upside": 0.65, "readiness": 0.35},
    "middle": {"upside": 0.45, "readiness": 0.55},
    "old": {"upside": 0.25, "readiness": 0.75},
    "unknown": {"upside": 0.50, "readiness": 0.50},
}

CONTRACT_SALARY_FORMULAS = {
    "rookie_value": {"upside": 0.55, "risk_scarcity": 0.45},
    "roster_ready_value": {"readiness": 1.0},
}

INJURY_CONTEXT_WEIGHTS = {
    "position_need": 0.55,
    "availability": 0.45,
}

INJURY_AVAILABILITY_FORMULA = {
    "risk_scarcity": 0.55,
    "readiness": 0.45,
}

PLAYER_PROFILE_FORMULAS = {
    "upside": {
        "age_development_curve": 0.35,
        "physical_athleticism": 0.25,
        "offensive_production": 0.15,
        "handling_playmaking": 0.10,
        "risk_scarcity": 0.15,
    },
    "readiness": {
        "offensive_production": 0.35,
        "shooting_ability": 0.20,
        "defensive_value": 0.20,
        "risk_scarcity": 0.15,
        "age_development_curve": 0.10,
    },
}

PREFERENCE_COMPONENTS = {
    "upside": {"upside": 1.0},
    "readiness": {"readiness": 1.0},
    "analytics": {"offensive_production": 0.35, "shooting_ability": 0.25, "defensive_value": 0.20, "risk_scarcity": 0.20},
    "shooting": {"shooting_ability": 0.70, "offensive_production": 0.30},
    "defense": {"defensive_value": 0.65, "physical_athleticism": 0.35},
    "safe": {"risk_scarcity": 0.70, "readiness": 0.30},
    "length": {"physical_athleticism": 0.65, "defensive_value": 0.35},
    "balanced": {"upside": 0.50, "readiness": 0.50},
}

COACH_SYSTEM_COMPONENTS = {
    "pace_space": {"shooting_ability": 0.45, "offensive_production": 0.30, "handling_playmaking": 0.25},
    "heliocentric": {"handling_playmaking": 0.50, "offensive_production": 0.35, "shooting_ability": 0.15},
    "movement": {"shooting_ability": 0.45, "handling_playmaking": 0.30, "readiness": 0.25},
    "defense": {"defensive_value": 0.55, "physical_athleticism": 0.30, "readiness": 0.15},
    "switching": {"defensive_value": 0.45, "physical_athleticism": 0.35, "upside": 0.20},
    "interior": {"physical_athleticism": 0.40, "defensive_value": 0.35, "offensive_production": 0.25},
    "balanced": {"upside": 0.50, "readiness": 0.50},
}

SALARY_PRESSURE_COLUMN = "salary_pressure"
CORE_AVG_AGE_COLUMN = "core_avg_age"
TEAM_STAGE_COLUMN = "team_stage"
FRONT_OFFICE_PREFERENCE_COLUMN = "front_office_preference"
COACH_SYSTEM_COLUMN = "coach_system"
HISTORY_PREFERENCE_COLUMN = "history_preference"
