# 纯离线 NBA 选秀球员-球队双向评分系统

这个评分器只读取本地 CSV 文件，不包含任何联网、爬取或 API 请求逻辑。

## 文件

- `config.py`：所有路径、权重、字段名、归一化区间、球队偏好参数。
- `draft_fit_scorer.py`：离线评分主程序。
- `data/2025/players_full_data.csv`：默认球员输入表。
- `data/2025/teams_template.csv`：球队输入模板，可直接替换为真实球队画像。
- `outputs/player_team_fit_matrix.csv`：默认输出矩阵。

## 运行

```powershell
python draft_fit_scorer.py
```

如果当前机器的 `python` 命令不可用，换成你本机安装的 Python 路径即可。Codex 工作区也可使用 bundled Python：

```powershell
C:\Users\MarkZ\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe draft_fit_scorer.py
```

指定自定义球队表和输出路径：

```powershell
python draft_fit_scorer.py --players data/2025/players_full_data.csv --teams data/2025/teams_template.csv --output outputs/player_team_fit_matrix.csv
```

## 输出

输出 CSV 是矩阵格式：

- 第一列：`player`
- 后续每列：一支球队
- 单元格：该球员对该球队的匹配度得分，范围 0-100

## 权重

球员维度：

- 年龄与发展曲线：10
- 身体与运动能力：15
- 进攻产量：15
- 投篮能力：12
- 持球与组织：10
- 防守价值：8
- 联赛与上下文校正：8
- 风险与稀缺性：7

球队维度：

- 战绩与阶段：3
- 阵容缺口：5
- 核心球员年龄：2
- 合同与薪资：2
- 伤病情况：2
- 管理层偏好：3
- 教练体系：2
- 历史选秀行为：1

用户给定权重合计为 105，程序严格保留这些权重，并用 105 做最终加权平均。

## 球队表字段

推荐字段：

- `team`：球队名
- `team_stage`：`rebuild`、`retool`、`playoff`、`contender`、`balanced`
- `needs_guard`、`needs_wing`、`needs_big`：阵容缺口，0-100
- `core_avg_age`：核心球员平均年龄
- `salary_pressure`：薪资压力，0-100
- `injury_guard`、`injury_wing`、`injury_big`：各位置伤病/轮换需求，0-100
- `front_office_preference`：`upside`、`readiness`、`analytics`、`shooting`、`defense`、`safe`、`length`、`balanced`
- `coach_system`：`pace_space`、`heliocentric`、`movement`、`defense`、`switching`、`interior`、`balanced`
- `history_preference`：同管理层偏好

如果你想手动覆盖某个球队维度，可以填这些 0-100 分字段：

- `record_stage_score`
- `roster_gap_score`
- `core_player_age_score`
- `contract_salary_score`
- `injury_context_score`
- `front_office_preference_score`
- `coach_system_score`
- `historical_draft_behavior_score`

覆盖列非空时，程序优先使用覆盖分。
