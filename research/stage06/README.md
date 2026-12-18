# 阶段 06 — 战斗模拟器 / 合法性校验器 / 排轴求解器骨架

更新日期：2026-12-17（Asia/Shanghai）  
负责人：BD模拟求解  
共享约定：`/workspace/bd2/project-brief.md`、`/workspace/bd2/TEAM.md`

## 目录

```
stage06/
  bd2_sim/           # Python 包
    config.py        # RuleConfig（已确认常量 + T1–T8/C1–C4 可切换）
    models.py        # 领域模型
    loader.py        # 对接 stage03/characters.json
    damage.py        # 阶段 02 伤害引擎
    range_util.py    # Mira 范围投影
    gameplay.py      # GameplayAdapter + 魔兽/公会战骨架 + Sandbox
    simulator.py     # 事件驱动确定性模拟器
    validator.py     # 独立合法性校验器
    solver.py        # 分层剪枝求解器初版
  tests/             # unittest
  examples/          # 可运行样例
  interface-spec.md  # 跨 Bot 接口规范
  README.md
```

## 环境

- Python 3（stdlib + unittest，无第三方依赖）
- 只读依赖：`stage01/`、`stage02/`、`stage03/`（**本阶段不修改它们**）

## 快速运行

```bash
cd /workspace/bd2/stage06
PYTHONPATH=/workspace/bd2/stage06 python3 -m unittest discover -s tests -v
PYTHONPATH=/workspace/bd2/stage06 python3 examples/run_damage_samples.py
PYTHONPATH=/workspace/bd2/stage06 python3 examples/run_multiturn_demo.py
PYTHONPATH=/workspace/bd2/stage06 python3 examples/run_solver_demo.py
```

## RuleConfig 一览

| 参数 | 默认 | 状态 | 说明 |
|---|---|---|---|
| `sp_recovered_same_turn_usable` | `False` | 已确认 | 本回合回复 SP 进 pending，下回合才可用 |
| `reposition_before_enemy_turn` | `False` | 已确认 | 敌方回合前不可调站位 |
| `weakness_chain_guaranteed_crit_threshold` | `3` | 已确认 T5 | 弱点连锁 **>3** 全部位必爆 |
| `effect_order` | `buff_before_debuff` | 已确认 | 有益效果先于有害效果 |
| `sp_overflow_lost` | `True` | 已确认 | SP 超上限丢失 |
| `preemptive_enters_cd` | `True` | 已确认 | 先发制人进冷却 |
| `different_costume_same_buff_stacks` | `True` | 已确认 T6 | 不同服装同类增益可叠加 |
| `t1_elemental_resist` | `0.50` | 待实测 | Ludens 50% vs GameKee 25%；光暗恒 0 |
| `t2_rounding_mode` | `botan_first_two_floor` | 待实测 | 另有 `gamekee_step_floor` / `no_floor` |
| `t3_fixed_dmg_blocked_by_energy_guard` | `True` | 待实测 | 固定伤害是否被能量防卫吸收 |
| `t4_dot_uses_chain` | `False` | 待实测 | DoT 是否吃当前连锁 |
| `t7_consumed_zones` | 见 config | 待实测 | 消耗伤害各乘区开关 |
| `t8_kry_liberated_marauder_skill_pct_override` | `None` | 待实测 | 克莱解放掠夺者教学倍率覆盖（默认用库） |
| `sp_conflict_policy` | `bd2db` | 待实测 C1–C4 | 亦可 `mira` |
| `self_destruct_summon_consumes_sp` | `False` | 待实测 | 自爆召唤物是否耗 SP |
| `self_destruct_summon_uses_action_slot` | `False` | 待实测 | 自爆召唤物是否占行动 |

预设：`RuleConfig.default_botan()`、`RuleConfig.gamekee_variant()`；支持 `to_dict` / `from_dict`。

## 与其它阶段的边界

- **不编造**缺失段数 / SP / 范围；符号段数与 SP 冲突以警告/显式字段保留。
- **阶段 04**（BD玩法研究）通过 `GameplayAdapter` 接入魔兽追踪 / 公会战。
- **阶段 05/08** 复现与搜索调用本包模拟器 + 校验器 + 求解器。
- 用户实测裁定后，由「提示词」同步，再切换 `RuleConfig` 默认值定稿（未经确认不改阶段 01–03 文件）。

详见 `interface-spec.md`。
