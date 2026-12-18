#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""阶段 02 伤害样例复算脚本（不是战斗模拟器）。

用法（在仓库内）:
  python3 /workspace/bd2/stage02/calc_samples.py

只复算 validation-samples.md 中的公开/教学数字，不连接游戏客户端。
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Literal


Rounding = Literal["botan_early_floor", "every_mul_floor", "no_floor"]


def floor0(x: float) -> int:
    return math.floor(x)


def mul(a: float, b: float, mode: Rounding) -> float:
    r = a * b
    if mode == "every_mul_floor":
        return float(floor0(r))
    return r


@dataclass
class HitInput:
    scale_stat: float
    skill_pct: float  # 1.5 = 150%
    atk_buff: float  # additive, e.g. 0.25 for +25%
    pressure: float = 0.0
    atk_debuff: float = 0.0
    is_crit: bool = False
    cdmg: float = 0.5  # 50% -> factor uses 0.5 addend
    crit_rate: float = 0.0  # for overflow only when is_crit
    chains_before: int = 0
    chain_dmg_bonus: float = 0.0
    vuln: float = 0.0
    aug: float = 0.0
    property_dmg: float = 0.0  # used if advantage
    advantage: bool = False
    disadvantage: bool = False
    property_resist: float = 0.0
    def_pct: float = 0.0
    def_debuff: float = 0.0
    damage_reductions: tuple[float, ...] = ()
    weak_point: float = 0.0
    ignore_def: bool = False
    ignore_dr: bool = False
    ignore_vuln: bool = False
    force_no_crit: bool = False


def effective_atk_mult(hit: HitInput) -> float:
    return 1.0 + hit.atk_buff * (1.0 - hit.pressure) - hit.atk_debuff


def crit_mult(hit: HitInput) -> float:
    if hit.force_no_crit or not hit.is_crit:
        return 1.0
    overflow = max(0.0, hit.crit_rate - 1.0)
    return 1.0 + hit.cdmg + 6.0 * overflow


def chain_mult(hit: HitInput) -> float:
    return 1.0 + (0.10 + hit.chain_dmg_bonus) * hit.chains_before


def vuln_aug_mult(hit: HitInput) -> float:
    vuln = 0.0 if hit.ignore_vuln else hit.vuln
    return 1.0 + vuln + hit.aug


def property_mult(hit: HitInput) -> float:
    if hit.advantage:
        return 1.0 + hit.property_dmg
    if hit.disadvantage:
        return 1.0 - hit.property_resist
    return 1.0


def defense_mult(hit: HitInput) -> float:
    if hit.ignore_def:
        return 1.0
    effective = hit.def_pct - hit.def_debuff
    effective = max(0.0, min(0.9, effective))
    return 1.0 - effective


def dr_mult(hit: HitInput) -> float:
    if hit.ignore_dr:
        return 1.0
    m = 1.0
    for r in hit.damage_reductions:
        m *= 1.0 - r
    return m


def calc_hit(hit: HitInput, mode: Rounding = "botan_early_floor") -> float:
    atk_m = effective_atk_mult(hit)
    if mode == "botan_early_floor":
        v = float(floor0(hit.scale_stat * atk_m))
        v = float(floor0(v * hit.skill_pct))
        # remaining factors: multiply without intermediate floor in BotAn writeup
        for f in (
            crit_mult(hit),
            chain_mult(hit),
            vuln_aug_mult(hit),
            property_mult(hit),
            defense_mult(hit),
            dr_mult(hit),
            1.0 + hit.weak_point,
        ):
            v *= f
        return max(1.0, v)
    if mode == "no_floor":
        v = hit.scale_stat * atk_m * hit.skill_pct
        for f in (
            crit_mult(hit),
            chain_mult(hit),
            vuln_aug_mult(hit),
            property_mult(hit),
            defense_mult(hit),
            dr_mult(hit),
            1.0 + hit.weak_point,
        ):
            v *= f
        return max(1.0, v)
    # every_mul_floor
    v = float(floor0(hit.scale_stat * atk_m))
    v = mul(v, hit.skill_pct, mode)
    for f in (
        crit_mult(hit),
        chain_mult(hit),
        vuln_aug_mult(hit),
        property_mult(hit),
        defense_mult(hit),
        1.0 + hit.weak_point,
    ):
        v = mul(v, f, mode)
    # DR as successive multiplies
    if not hit.ignore_dr:
        for r in hit.damage_reductions:
            v = mul(v, 1.0 - r, mode)
    return max(1.0, v)


def section(title: str) -> None:
    print("\n" + "=" * 60)
    print(title)
    print("=" * 60)


def main() -> None:
    section("样例 A：BotAn 实战对照（声称与游戏差约 1）")
    # From BotAn: ATK 3133, buffs 115%+240%, skill 150%, DEF 25% left (75% factor),
    # aug 200%, crit with 680.44% + 6*10% overflow, property 60%
    hit = HitInput(
        scale_stat=3133,
        skill_pct=1.5,
        atk_buff=1.15 + 2.40,
        is_crit=True,
        cdmg=6.8044,
        crit_rate=1.10,  # overflow 10% -> +60% cdmg already in writeup as separate; use cdmg only path
        chains_before=0,
        aug=2.0,
        advantage=True,
        property_dmg=0.60,
        def_pct=0.25,
    )
    # BotAn wrote overflow as added inside crit bracket: 100%+680.44%+6*10%
    # Our crit_mult with cdmg=6.8044 and crit_rate=1.10 adds +0.6 -> 8.4044 OK
    dmg = calc_hit(hit, "botan_early_floor")
    print(f"botan_early_floor => {dmg:.4f} (期望约 646930.37)")
    print(f"floor => {floor0(dmg)} (期望约 646930)")

    section("样例 B：BD2 Guide Kry/Arines 教学比（相对关系）")
    # 假设输入，仅验证 +25% ATK 使 Normal 从 1280→1600 的比例
    # 反推：1280 = ATK*skill*def_factor；用 ATK=1000, def=0.5 => skill_pct = 1280/500 = 2.56
    # 注意：与 BD2DB 文案中 Liberated Marauder +0 的 80%×2 不一致，仅作比例演示
    base = HitInput(scale_stat=1000, skill_pct=2.56, atk_buff=0.0, def_pct=0.5, cdmg=0.5)
    buffed = HitInput(scale_stat=1000, skill_pct=2.56, atk_buff=0.25, def_pct=0.5, cdmg=0.5)
    n0 = calc_hit(base, "botan_early_floor")
    n1 = calc_hit(buffed, "botan_early_floor")
    c0 = calc_hit(HitInput(**{**base.__dict__, "is_crit": True}), "botan_early_floor")
    c1 = calc_hit(HitInput(**{**buffed.__dict__, "is_crit": True}), "botan_early_floor")
    print(f"Normal {n0:.0f} -> {n1:.0f} (期望 1280 -> 1600)")
    print(f"Crit   {c0:.0f} -> {c1:.0f} (期望 1920 -> 2400)")
    print(f"Average with p=0.31: {n1*0.69 + c1*0.31:.0f} (期望 1848)")

    section("样例 C：多段动态连锁（假设输入）")
    # ATK 1000, skill 100%/hit ×3, no other bonuses, DEF 0, chains start 0
    total = 0.0
    chains = 0
    for i in range(3):
        h = HitInput(scale_stat=1000, skill_pct=1.0, atk_buff=0.0, chains_before=chains, def_pct=0.0)
        d = calc_hit(h, "no_floor")
        print(f"  hit{i+1}: chains_before={chains}, mult={chain_mult(h):.2f}, dmg={d:.0f}")
        total += d
        chains += 1
    print(f"total={total:.0f} (期望 1000+1100+1200=3300)")

    section("样例 D：GameKee 属性/防御小样本（逐步抹零）")
    # 火怪 ATK 117 vs 各目标；这里用「来自敌人的伤害」视角复算其公布数字
    atk = 117.0
    print(f"同属性无防: {atk} (期望 117)")
    print(f"克制无防 *1.5: {atk*1.5} (期望 175.5≈175)")
    print(f"被克制抵抗25%: {atk*0.75} (期望 87.75)")
    a = floor0(atk * 0.85)
    b = floor0(a * 0.75)
    c = floor0(b * 0.35)
    print(f"被克制+15%防+65%减伤 逐步取整: {a}->{b}->{c} (文中约 74 再 *0.35≈26，差 1)")

    section("样例 E：固定伤害（忽略防御/减伤/脆弱/致命）假设输入")
    fixed = HitInput(
        scale_stat=2000,
        skill_pct=1.75,  # Justia Knight of Blood +0 段倍率示意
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
        ignore_def=True,
        ignore_dr=True,
        ignore_vuln=True,
        force_no_crit=True,
    )
    d_fixed = calc_hit(fixed, "no_floor")
    print(f"fixed-style => {d_fixed:.0f}")
    print("  组成: 2000*(1+0.5)*1.75 * chain1.5 * aug1.5 * prop1.5")
    print("  = 3000*1.75*1.5*1.5*1.5 =", 3000 * 1.75 * 1.5 * 1.5 * 1.5)

    section("样例 F：物理 vs 魔法同结构（假设输入）")
    phys = HitInput(scale_stat=2000, skill_pct=2.0, atk_buff=0.5, def_pct=0.4, vuln=0.3)
    mag = HitInput(scale_stat=2000, skill_pct=2.0, atk_buff=0.5, def_pct=0.4, vuln=0.3)  # MRES as def_pct
    print(f"phys={calc_hit(phys,'no_floor'):.0f}, magic={calc_hit(mag,'no_floor'):.0f} (同输入应相同)")


if __name__ == "__main__":
    main()
