#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""阶段 06 规则配置：已确认常量 + 待实测可切换参数。"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field, replace
from typing import Any, Dict, Literal, Optional

RoundingMode = Literal["botan_first_two_floor", "gamekee_step_floor", "no_floor"]
SpConflictPolicy = Literal["bd2db", "mira"]
EffectOrder = Literal["buff_before_debuff", "text_order"]


@dataclass
class ConsumedDamageZones:
    """T7：消耗伤害乘区开关（资料不足，默认按 stage02 较有把握的子集）。"""

    atk_buff: bool = True
    crit: bool = False
    chain: bool = True
    vuln: bool = False
    aug: bool = True
    property: bool = True
    defense: bool = False
    damage_reduction: bool = False
    energy_guard_blocks: bool = False  # stage02: energyGuard ignored


@dataclass
class RuleConfig:
    """战斗 / 伤害规则配置。

    已确认规则以字段默认值固化，文档标注来源；争议项显式可切换，默认值标注来源与状态。
    """

    # ----- 已确认（阶段 01 用户裁定 / T5 T6）-----
    sp_recovered_same_turn_usable: bool = False
    reposition_before_enemy_turn: bool = False
    weakness_chain_guaranteed_crit_threshold: int = 3  # chain > 3 即 >=4 时全部位必爆（T5）
    effect_order: EffectOrder = "buff_before_debuff"
    sp_overflow_lost: bool = True
    preemptive_enters_cd: bool = True
    different_costume_same_buff_stacks: bool = True  # T6

    # ----- 争议可切换（阶段 02 待实测）-----
    # T1：水火风被克制默认抵抗；光暗抵抗恒为 0
    t1_elemental_resist: float = 0.50  # Ludens 默认；GameKee 2023 = 0.25
    t1_light_dark_resist: float = 0.0

    # T2：取整
    t2_rounding_mode: RoundingMode = "botan_first_two_floor"

    # T3：固定伤害是否被能量防卫吸收
    t3_fixed_dmg_blocked_by_energy_guard: bool = True  # Ludens/BotAn；神ゲー=False

    # T4：DoT 是否吃当前连锁加伤
    t4_dot_uses_chain: bool = False

    # T7：消耗伤害乘区（整组可替换）
    t7_consumed_zones: ConsumedDamageZones = field(default_factory=ConsumedDamageZones)

    # T8：克莱「解放掠夺者」教学绝对数字 vs 角色库倍率（仅影响显式覆盖，不编造）
    # None = 始终使用 stage03 服装技能倍率；浮点 = 可选教学覆盖（仅标记用途）
    t8_kry_liberated_marauder_skill_pct_override: Optional[float] = None

    # SP 冲突来源（C1–C4 等带 sp_conflict 的服装）
    sp_conflict_policy: SpConflictPolicy = "bd2db"

    # 自爆召唤物（stage03 gaps：3 套缺 SP/CD）
    self_destruct_summon_consumes_sp: bool = False
    self_destruct_summon_uses_action_slot: bool = False

    # ----- 其它已核实数值常量（阶段 02 caps）-----
    chain_base_bonus: float = 0.10
    chain_cap: int = 100
    def_mres_cap: float = 0.90
    min_hit_damage: float = 1.0
    atk_matk_cap: float = 100_000.0
    hp_in_damage_cap: float = 50_000.0
    crit_rate_roll_cap: float = 1.0
    crit_overflow_to_cdmg_ratio: float = 6.0
    base_property_dmg: float = 0.50  # 常见社区默认；可被 HitInput.property_dmg 覆盖
    sp_default_cap: int = 20
    sp_default_regen_per_turn: int = 4

    # 元数据
    preset_name: str = "default_botan"
    notes: tuple[str, ...] = (
        "T1–T4/T7/T8 待用户游戏内实测裁定；默认值仅作骨架可运行假设并标注来源。",
        "T5/T6 及阶段 01 同回合 SP、站位、效果顺序、SP 溢出、先发制人 CD、跨服装增益叠加已按用户确认固化。",
    )

    # ----- 工厂 -----
    @classmethod
    def default_botan(cls) -> "RuleConfig":
        return cls(
            t1_elemental_resist=0.50,
            t2_rounding_mode="botan_first_two_floor",
            t3_fixed_dmg_blocked_by_energy_guard=True,
            t4_dot_uses_chain=False,
            sp_conflict_policy="bd2db",
            preset_name="default_botan",
        )

    @classmethod
    def gamekee_variant(cls) -> "RuleConfig":
        return cls(
            t1_elemental_resist=0.25,
            t2_rounding_mode="gamekee_step_floor",
            t3_fixed_dmg_blocked_by_energy_guard=False,  # 对齐神ゲー侧「固定无视防卫」倾向，仍待实测
            t4_dot_uses_chain=False,
            sp_conflict_policy="mira",
            preset_name="gamekee_variant",
        )

    def with_updates(self, **kwargs: Any) -> "RuleConfig":
        return replace(self, **kwargs)

    def to_dict(self) -> Dict[str, Any]:
        d = asdict(self)
        return d

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "RuleConfig":
        raw = dict(data)
        zones = raw.pop("t7_consumed_zones", None)
        if isinstance(zones, dict):
            raw["t7_consumed_zones"] = ConsumedDamageZones(**{
                k: zones[k] for k in ConsumedDamageZones.__dataclass_fields__ if k in zones
            })
        known = {f.name for f in cls.__dataclass_fields__.values()}  # type: ignore[attr-defined]
        filtered = {k: v for k, v in raw.items() if k in known}
        return cls(**filtered)

    def resist_for_disadvantage(self, element: Optional[str]) -> float:
        """被克制时的属性抵抗。光/暗恒为 t1_light_dark_resist。"""
        if element in ("光", "暗", "light", "dark", "Light", "Dark"):
            return float(self.t1_light_dark_resist)
        return float(self.t1_elemental_resist)


# 兼容 stage02 calc_samples 命名
ROUNDING_ALIAS = {
    "botan_early_floor": "botan_first_two_floor",
    "botan_first_two_floor": "botan_first_two_floor",
    "every_mul_floor": "gamekee_step_floor",
    "gamekee_step_floor": "gamekee_step_floor",
    "no_floor": "no_floor",
}
