# 阶段 06 接口规范（给「提示词」/ BD玩法研究 / BD排轴实战）

更新日期：2026-12-17（Asia/Shanghai）

## 1. 包导入

```python
import sys
sys.path.insert(0, "/workspace/bd2/stage06")
from bd2_sim import (
    RuleConfig,
    load_characters_json,
    CombatSimulator,
    LegalityValidator,
    RotationSolver,
    SolverConfig,
    GenericSandboxAdapter,
    FiendHuntAdapter,
    GuildRaidAdapter,
)
from bd2_sim.models import UnitBuild, ActionPlan, TurnPlan, RotationPlan, EnemyPart
```

## 2. RuleConfig

- 构造：`RuleConfig.default_botan()` / `RuleConfig.gamekee_variant()` / `RuleConfig.from_dict(d)`
- 修改副本：`cfg.with_updates(t1_elemental_resist=0.25, ...)`
- 序列化：`cfg.to_dict()`
- **已确认字段不得在未获用户确认时改默认值**；争议项仅通过显式参数切换。

### 争议项开关（待实测）

| ID | 字段 | 选项 |
|---|---|---|
| T1 | `t1_elemental_resist` | `0.50` / `0.25`（光暗用 `t1_light_dark_resist=0`） |
| T2 | `t2_rounding_mode` | `botan_first_two_floor` / `gamekee_step_floor` / `no_floor` |
| T3 | `t3_fixed_dmg_blocked_by_energy_guard` | `True` / `False` |
| T4 | `t4_dot_uses_chain` | `False` / `True` |
| T7 | `t7_consumed_zones: ConsumedDamageZones` | 各乘区 bool |
| T8 | `t8_kry_liberated_marauder_skill_pct_override` | `None`=用库；浮点=覆盖 |
| C1–C4 | `sp_conflict_policy` | `bd2db` / `mira` |
| 召唤 | `self_destruct_summon_consumes_sp` / `self_destruct_summon_uses_action_slot` | bool |

## 3. 数据加载

```python
repo = load_characters_json("/workspace/bd2/stage03/characters.json")
repo.character_count  # 88
repo.costume_count    # 194
repo.summons          # 4
repo.get_character("Lathel") / repo.get_character("拉德尔")
repo.get_costume("Lathel_1")
repo.iter_sp_conflicts()
repo.symbolic_hit_counts()  # 非整数段数显式列表
```

`UnitBuild` 必须显式 `enhance=0..5`，不默认 +5；潜能槽 `enabled_potential_slots`；面板可空（回落 `base_stats_max_level`，**非毕业装**）。

## 4. GameplayAdapter（阶段 04 接入点）

```python
class GameplayAdapter(ABC):
    def setup(self) -> GameplaySetup: ...
    def initial_enemies(self) -> list[EnemyPart]: ...
    def validate_party(self, party) -> list[Violation]: ...
    def on_player_turn_start(self, state, config) -> BattleState: ...
    def on_enemy_turn(self, state, config) -> BattleState: ...
    def on_turn_end(self, state, config) -> BattleState: ...
    def is_battle_over(self, state) -> bool: ...
    def score(self, state) -> float: ...
    def survival_ok(self, state) -> bool: ...
```

- `GenericSandboxAdapter`：阶段 06 测试用，可配回合/SP/敌方格子。
- `FiendHuntAdapter` / `GuildRaidAdapter`：**骨架**；`validate_party` 会带 `ADAPTER_STUB` 提示，待 BD玩法研究填入 stage04 模型。
- 魔兽追踪与公会战必须用**两个独立 adapter 实例/子类**，禁止混用规则。

`GameplaySetup` 字段：`max_turns`, `party_size`, `starting_sp`, `sp_cap`, `sp_regen_per_turn`, `enemy_rows/cols`, `player_rows/cols`, `extras`。

`EnemyPart`：`part_id, name, row, col, hp, max_hp, def_pct, mres_pct, element, is_weak_point, shared_hp_pool, energy_guard, damage_reductions, statuses`。

## 5. 模拟器 / 校验器 / 求解器

```python
sim = CombatSimulator(repo, cfg, adapter)
result = sim.simulate(RotationPlan(turns=..., party=...))
# result.per_turn_damage, result.final_state.event_log, cumulative_damage

validator = LegalityValidator(repo, cfg, adapter)
vr = validator.validate(plan)  # vr.valid, vr.violations[]

solver = RotationSolver(repo, party, cfg, adapter, SolverConfig(max_turns=2, exact_search=True))
sr = solver.solve()  # sr.plans, sr.scores, sr.stats, sr.best_score
```

### 排轴数据结构

- `ActionPlan(unit_id, costume_id, target_cell, target_part_id, is_basic_attack=False, is_preemptive=False, skip=False)`
- `TurnPlan(turn_index, actions, formation=None)`  
  - 若 `formation` 含 `("__before_enemy__", r, c)` 且配置禁止敌前回撤位 → `REPOSITION_BEFORE_ENEMY`
- `RotationPlan(turns, party, label="")`

### 校验 rule_code（节选）

`SP_DEFICIT`, `CD_ACTIVE`, `COSTUME_NOT_OWNED`, `COSTUME_MISSING`, `UNIT_NOT_IN_PARTY`, `MULTI_ACTION`, `TARGET_OOB`, `TARGET_INVALID`, `RANGE_EMPTY`, `TURN_LIMIT`, `PARTY_SIZE`, `REPOSITION_BEFORE_ENEMY`, `SP_UNRESOLVED`, `ADAPTER_STUB`

## 6. 伤害引擎

对齐 `stage02/calc_samples.py`：`calc_hit` / `calc_multi_hit` / `run_stage02_sample_values`。  
样例 A/B/C/E/F 应在 `default_botan` 下复现。

## 7. 已知数据缺口（不编造）

- C1–C4 `sp_conflict`：计算时按 `sp_conflict_policy` 选源并写警告。
- 3 个自爆召唤物缺 SP/CD；由 `self_destruct_summon_*` 开关与 `repo.warnings` 标出。
- Mira 范围 `verification=社区推导`；投影算法见 `range_util.project_hits`。
- 符号/非整数 `hit_count`：`symbolic_hit_counts()` 列出；模拟器对该技能伤害记 0 并打 warning，不猜段数。
- T7 消耗伤害乘区、T8 克莱教学倍率：仅开关，无实测前不做定论。

## 8. 定稿流程

用户实测 →「提示词」裁定 → 同步本包 `RuleConfig` 默认值 / 必要时请 BD 修订 stage01–03 → 阶段 04 adapter 实装 → 阶段 05/08 调用。
