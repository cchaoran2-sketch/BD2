#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import math
import unittest

from bd2_sim.config import RuleConfig
from bd2_sim.damage import HitInput, calc_hit, calc_multi_hit, floor0, run_stage02_sample_values
from bd2_sim.models import DamageType


class TestDamageEngine(unittest.TestCase):
    def test_stage02_samples_botan(self):
        out = run_stage02_sample_values(RuleConfig.default_botan())
        self.assertAlmostEqual(out["A"], 646930.3709, places=3)
        self.assertEqual(floor0(out["A"]), 646930)
        self.assertAlmostEqual(out["B_n0"], 1280, places=5)
        self.assertAlmostEqual(out["B_n1"], 1600, places=5)
        self.assertAlmostEqual(out["B_c0"], 1920, places=5)
        self.assertAlmostEqual(out["B_c1"], 2400, places=5)
        self.assertEqual(out["C_hits"], [1000, 1100, 1200])
        self.assertEqual(out["C_total"], 3300)
        self.assertAlmostEqual(out["E"], 17718.75, places=5)
        self.assertAlmostEqual(out["F"], 4680, places=5)

    def test_t1_resist_sensitivity(self):
        hit = HitInput(scale_stat=1000, skill_pct=1.0, disadvantage=True, property_resist=0.0, element="火")
        # explicit resist path (calc_samples style)
        d50 = calc_hit(HitInput(scale_stat=1000, skill_pct=1.0, disadvantage=True, property_resist=0.50), RuleConfig.default_botan())
        d25 = calc_hit(HitInput(scale_stat=1000, skill_pct=1.0, disadvantage=True, property_resist=0.25), RuleConfig.gamekee_variant())
        self.assertAlmostEqual(d50, 500, places=5)
        self.assertAlmostEqual(d25, 750, places=5)
        # config resist path
        cfg50 = RuleConfig.default_botan()
        cfg25 = RuleConfig.gamekee_variant()
        self.assertAlmostEqual(calc_hit(hit, cfg50, use_config_resist=True), 500, places=5)
        self.assertAlmostEqual(calc_hit(hit, cfg25, use_config_resist=True), 750, places=5)
        # light/dark always 0
        hit_l = HitInput(scale_stat=1000, skill_pct=1.0, disadvantage=True, element="光")
        self.assertAlmostEqual(calc_hit(hit_l, cfg50, use_config_resist=True), 1000, places=5)

    def test_t2_rounding_modes(self):
        hit = HitInput(scale_stat=117, skill_pct=1.0, atk_buff=0.0, disadvantage=True, property_resist=0.25, def_pct=0.15, damage_reductions=(0.65,))
        botan = RuleConfig.default_botan().with_updates(t2_rounding_mode="botan_first_two_floor")
        gk = RuleConfig.default_botan().with_updates(t2_rounding_mode="gamekee_step_floor")
        # gamekee path from sample D
        a = floor0(117 * 1.0)
        # with disadvantage 0.75 and def etc — use successive like sample
        d_gk = calc_hit(hit, gk)
        d_bot = calc_hit(hit, botan)
        self.assertNotEqual(d_gk, d_bot)

    def test_t3_energy_guard_fixed(self):
        hit = HitInput(
            scale_stat=1000,
            skill_pct=1.0,
            damage_type=DamageType.FIXED,
            energy_guard=500,
            atk_buff=0.0,
        )
        blocked = RuleConfig.default_botan()  # T3 True
        free = RuleConfig.default_botan().with_updates(t3_fixed_dmg_blocked_by_energy_guard=False)
        self.assertAlmostEqual(calc_hit(hit, blocked), 500, places=5)
        self.assertAlmostEqual(calc_hit(hit, free), 1000, places=5)

    def test_t4_dot_chain(self):
        hit = HitInput(scale_stat=1000, skill_pct=1.0, chains_before=5, damage_type=DamageType.DOT)
        off = RuleConfig.default_botan().with_updates(t4_dot_uses_chain=False, t2_rounding_mode="no_floor")
        on = RuleConfig.default_botan().with_updates(t4_dot_uses_chain=True, t2_rounding_mode="no_floor")
        self.assertAlmostEqual(calc_hit(hit, off), 1000, places=5)
        self.assertAlmostEqual(calc_hit(hit, on), 1000 * (1 + 0.1 * 5), places=5)

    def test_t7_consumed_zones(self):
        from bd2_sim.config import ConsumedDamageZones
        hit = HitInput(
            scale_stat=1000,
            skill_pct=1.0,
            atk_buff=0.5,
            chains_before=2,
            vuln=1.0,
            aug=0.5,
            damage_type=DamageType.CONSUMED,
            def_pct=0.5,
        )
        cfg = RuleConfig.default_botan().with_updates(
            t2_rounding_mode="no_floor",
            t7_consumed_zones=ConsumedDamageZones(
                atk_buff=True, crit=False, chain=True, vuln=False, aug=True, property=True, defense=False, damage_reduction=False
            ),
        )
        d = calc_hit(hit, cfg)
        # atk 1.5 * chain 1.2 * aug 1.5 = 2.7 * 1000 = 2700; vuln/def ignored
        self.assertAlmostEqual(d, 2700, places=5)

    def test_multi_hit_dynamic_chain(self):
        cfg = RuleConfig.default_botan().with_updates(t2_rounding_mode="no_floor")
        mh = calc_multi_hit(HitInput(scale_stat=1000, skill_pct=1.0), 3, cfg)
        self.assertEqual([h.damage for h in mh.hits], [1000, 1100, 1200])


if __name__ == "__main__":
    unittest.main()
