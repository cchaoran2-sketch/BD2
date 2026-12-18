#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""阶段 06 伤害引擎：对齐 stage02/calc_samples.py 与 damage-model.json。"""

from __future__ import annotations

import math
from dataclasses import dataclass, replace
from typing import List, Optional, Tuple

from .config import ROUNDING_ALIAS, RuleConfig
from .models import DamageType, HitResult, MultiHitResult


def floor0(x: float) -> int:
    return math.floor(x)


def _mul(a: float, b: float, step_floor: bool) -> float:
    r = a * b
    if step_floor:
        return float(floor0(r))
    return r


@dataclass
class HitInput:
    scale_stat: float
    skill_pct: float  # 1.5 = 150%
    atk_buff: float = 0.0
    pressure: float = 0.0
    atk_debuff: float = 0.0
    is_crit: bool = False
    cdmg: float = 0.5
    crit_rate: float = 0.0
    chains_before: int = 0
    chain_dmg_bonus: float = 0.0
    vuln: float = 0.0
    aug: float = 0.0
    property_dmg: float = 0.0
    advantage: bool = False
    disadvantage: bool = False
    property_resist: float = 0.0
    def_pct: float = 0.0
    def_debuff: float = 0.0
    damage_reductions: Tuple[float, ...] = ()
    weak_point: float = 0.0
    ignore_def: bool = False
    ignore_dr: bool = False
    ignore_vuln: bool = False
    force_no_crit: bool = False
    damage_type: DamageType = DamageType.NORMAL
    energy_guard: float = 0.0
    element: Optional[str] = None


def effective_atk_mult(hit: HitInput) -> float:
    return 1.0 + hit.atk_buff * (1.0 - hit.pressure) - hit.atk_debuff


def crit_mult(hit: HitInput) -> float:
    if hit.force_no_crit or not hit.is_crit:
        return 1.0
    overflow = max(0.0, hit.crit_rate - 1.0)
    return 1.0 + hit.cdmg + 6.0 * overflow


def chain_mult(hit: HitInput, cfg: RuleConfig) -> float:
    chains = min(hit.chains_before, cfg.chain_cap)
    return 1.0 + (cfg.chain_base_bonus + hit.chain_dmg_bonus) * chains


def vuln_aug_mult(hit: HitInput) -> float:
    vuln = 0.0 if hit.ignore_vuln else hit.vuln
    return 1.0 + vuln + hit.aug


def property_mult_explicit(hit: HitInput) -> float:
    """与 stage02 calc_samples 完全一致：不自动填 config 抵抗。"""
    if hit.advantage:
        return 1.0 + hit.property_dmg
    if hit.disadvantage:
        return 1.0 - hit.property_resist
    return 1.0


def property_mult(hit: HitInput, cfg: RuleConfig) -> float:
    if hit.advantage:
        prop = hit.property_dmg if hit.property_dmg != 0.0 else cfg.base_property_dmg
        return 1.0 + prop
    if hit.disadvantage:
        resist = hit.property_resist
        if hit.property_resist == 0.0:
            resist = cfg.resist_for_disadvantage(hit.element)
        else:
            resist = hit.property_resist
        return 1.0 - resist
    return 1.0


def defense_mult(hit: HitInput, cfg: RuleConfig) -> float:
    if hit.ignore_def:
        return 1.0
    effective = hit.def_pct - hit.def_debuff
    effective = max(0.0, min(cfg.def_mres_cap, effective))
    return 1.0 - effective


def dr_mult(hit: HitInput) -> float:
    if hit.ignore_dr:
        return 1.0
    m = 1.0
    for r in hit.damage_reductions:
        m *= 1.0 - r
    return m


def _apply_special_flags(hit: HitInput, cfg: RuleConfig) -> HitInput:
    dt = hit.damage_type
    if dt == DamageType.NORMAL:
        return hit
    if dt == DamageType.FIXED:
        return replace(hit, force_no_crit=True, ignore_def=True, ignore_dr=True, ignore_vuln=True)
    if dt == DamageType.PURE:
        return replace(hit, ignore_def=True, ignore_dr=True, ignore_vuln=True)
    if dt == DamageType.CONSUMED:
        z = cfg.t7_consumed_zones
        return replace(
            hit,
            force_no_crit=(not z.crit) or hit.force_no_crit,
            ignore_def=not z.defense,
            ignore_dr=not z.damage_reduction,
            ignore_vuln=not z.vuln,
            atk_buff=hit.atk_buff if z.atk_buff else 0.0,
            aug=hit.aug if z.aug else 0.0,
        )
    if dt == DamageType.COLLISION:
        return replace(hit, atk_buff=0.0)
    return hit


def calc_hit(
    hit: HitInput,
    config: Optional[RuleConfig] = None,
    *,
    use_config_resist: bool = False,
) -> float:
    """计算单段伤害。默认对齐 stage02 calc_samples.calc_hit。"""
    cfg = config or RuleConfig.default_botan()
    mode = ROUNDING_ALIAS.get(cfg.t2_rounding_mode, cfg.t2_rounding_mode)
    hit2 = _apply_special_flags(hit, cfg)

    if hit2.damage_type == DamageType.KNOCKBACK_FLAT:
        return max(cfg.min_hit_damage, 1.0)

    use_chain = True
    use_property = True
    use_aug = True
    use_atk = True
    if hit2.damage_type == DamageType.DOT and not cfg.t4_dot_uses_chain:
        use_chain = False
    if hit2.damage_type == DamageType.CONSUMED:
        z = cfg.t7_consumed_zones
        use_chain = z.chain
        use_property = z.property
        use_aug = z.aug
        use_atk = z.atk_buff

    atk_m = effective_atk_mult(hit2) if use_atk else 1.0
    c_m = crit_mult(hit2)
    ch_m = chain_mult(hit2, cfg) if use_chain else 1.0

    if hit2.damage_type == DamageType.FIXED:
        va_m = 1.0 + (hit2.aug if use_aug else 0.0)
    elif hit2.damage_type == DamageType.CONSUMED and not use_aug:
        va_m = 1.0 + (0.0 if hit2.ignore_vuln else hit2.vuln)
    else:
        va_m = vuln_aug_mult(hit2)

    if use_property:
        p_m = property_mult(hit2, cfg) if use_config_resist else property_mult_explicit(hit2)
    else:
        p_m = 1.0
    d_m = defense_mult(hit2, cfg)
    r_m = dr_mult(hit2)
    w_m = 1.0 + hit2.weak_point

    if mode == "botan_first_two_floor":
        v = float(floor0(hit2.scale_stat * atk_m))
        v = float(floor0(v * hit2.skill_pct))
        for f in (c_m, ch_m, va_m, p_m, d_m, r_m, w_m):
            v *= f
        dmg = max(cfg.min_hit_damage, v)
    elif mode == "no_floor":
        v = hit2.scale_stat * atk_m * hit2.skill_pct
        for f in (c_m, ch_m, va_m, p_m, d_m, r_m, w_m):
            v *= f
        dmg = max(cfg.min_hit_damage, v)
    else:
        v = float(floor0(hit2.scale_stat * atk_m))
        v = _mul(v, hit2.skill_pct, True)
        for f in (c_m, ch_m, va_m, p_m, d_m, w_m):
            v = _mul(v, f, True)
        if not hit2.ignore_dr:
            for r in hit2.damage_reductions:
                v = _mul(v, 1.0 - r, True)
        dmg = max(cfg.min_hit_damage, v)

    if hit2.energy_guard > 0:
        blocked = False
        if hit2.damage_type == DamageType.NORMAL:
            blocked = True
        elif hit2.damage_type == DamageType.FIXED:
            blocked = bool(cfg.t3_fixed_dmg_blocked_by_energy_guard)
        elif hit2.damage_type == DamageType.PURE:
            blocked = False
        elif hit2.damage_type == DamageType.CONSUMED:
            blocked = bool(cfg.t7_consumed_zones.energy_guard_blocks)
        elif hit2.damage_type == DamageType.DOT:
            blocked = True
        if blocked:
            absorbed = min(dmg, hit2.energy_guard)
            dmg = dmg - absorbed

    return dmg


def calc_hit_detailed(
    hit: HitInput,
    config: Optional[RuleConfig] = None,
    *,
    use_config_resist: bool = False,
) -> HitResult:
    cfg = config or RuleConfig.default_botan()
    dmg = calc_hit(hit, cfg, use_config_resist=use_config_resist)
    crit_applies = bool(
        hit.is_crit
        and not hit.force_no_crit
        and hit.damage_type not in (DamageType.FIXED, DamageType.KNOCKBACK_FLAT)
    )
    return HitResult(
        damage=dmg,
        is_crit=crit_applies,
        chains_before=hit.chains_before,
        factors={
            "atk_mult": effective_atk_mult(hit),
            "crit_mult": crit_mult(hit),
            "chain_mult": chain_mult(hit, cfg),
            "vuln_aug_mult": vuln_aug_mult(hit),
            "property_mult": property_mult_explicit(hit),
            "defense_mult": defense_mult(hit, cfg),
            "dr_mult": dr_mult(hit),
            "weak_point_mult": 1.0 + hit.weak_point,
        },
    )


def calc_multi_hit(
    base: HitInput,
    hit_count: int,
    config: Optional[RuleConfig] = None,
    *,
    start_chains: Optional[int] = None,
    increment_chain_per_hit: bool = True,
    force_crit_from_weakness: bool = False,
    use_config_resist: bool = False,
) -> MultiHitResult:
    cfg = config or RuleConfig.default_botan()
    chains = base.chains_before if start_chains is None else start_chains
    hits: List[HitResult] = []
    total = 0.0
    for _ in range(max(0, hit_count)):
        is_crit = True if force_crit_from_weakness else base.is_crit
        h = replace(base, chains_before=chains, is_crit=is_crit)
        hr = calc_hit_detailed(h, cfg, use_config_resist=use_config_resist)
        hits.append(hr)
        total += hr.damage
        if increment_chain_per_hit:
            chains = min(cfg.chain_cap, chains + 1)
    return MultiHitResult(hits=hits, total_damage=total, chains_after=chains)


def guaranteed_crit_by_weakness_chain(weakness_chain: int, config: RuleConfig) -> bool:
    """T5：弱点连锁 > threshold（默认 3）时全部位必爆。"""
    return weakness_chain > config.weakness_chain_guaranteed_crit_threshold


def run_stage02_sample_values(config: Optional[RuleConfig] = None) -> dict:
    cfg = config or RuleConfig.default_botan()
    out = {}
    cfg_a = cfg.with_updates(t2_rounding_mode="botan_first_two_floor")

    hit_a = HitInput(
        scale_stat=3133,
        skill_pct=1.5,
        atk_buff=1.15 + 2.40,
        is_crit=True,
        cdmg=6.8044,
        crit_rate=1.10,
        chains_before=0,
        aug=2.0,
        advantage=True,
        property_dmg=0.60,
        def_pct=0.25,
    )
    out["A"] = calc_hit(hit_a, cfg_a)

    base = HitInput(scale_stat=1000, skill_pct=2.56, atk_buff=0.0, def_pct=0.5, cdmg=0.5)
    buffed = HitInput(scale_stat=1000, skill_pct=2.56, atk_buff=0.25, def_pct=0.5, cdmg=0.5)
    out["B_n0"] = calc_hit(base, cfg_a)
    out["B_n1"] = calc_hit(buffed, cfg_a)
    out["B_c0"] = calc_hit(replace(base, is_crit=True), cfg_a)
    out["B_c1"] = calc_hit(replace(buffed, is_crit=True), cfg_a)

    cfg_c = cfg.with_updates(t2_rounding_mode="no_floor")
    mh = calc_multi_hit(
        HitInput(scale_stat=1000, skill_pct=1.0, atk_buff=0.0, def_pct=0.0, chains_before=0),
        3,
        cfg_c,
    )
    out["C_total"] = mh.total_damage
    out["C_hits"] = [h.damage for h in mh.hits]

    hit_e = HitInput(
        scale_stat=2000,
        skill_pct=1.75,
        atk_buff=0.5,
        is_crit=True,
        cdmg=5.0,
        chains_before=5,
        vuln=1.0,
        aug=0.5,
        advantage=True,
        property_dmg=0.5,
        def_pct=0.5,
        damage_reductions=(0.5,),
        damage_type=DamageType.FIXED,
    )
    out["E"] = calc_hit(hit_e, cfg_a)

    hit_f = HitInput(
        scale_stat=2000,
        skill_pct=2.0,
        atk_buff=0.5,
        vuln=0.3,
        def_pct=0.4,
    )
    out["F"] = calc_hit(hit_f, cfg_a)
    return out
