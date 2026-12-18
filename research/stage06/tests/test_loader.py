#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import unittest
from pathlib import Path

from bd2_sim.config import RuleConfig
from bd2_sim.loader import load_characters_json, resolve_sp_for_costume


class TestLoader(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.repo = load_characters_json("/workspace/bd2/stage03/characters.json")

    def test_counts(self):
        self.assertEqual(self.repo.character_count, 88)
        self.assertEqual(self.repo.costume_count, 194)
        self.assertEqual(len(self.repo.summons), 4)
        meta = self.repo.meta
        self.assertEqual(meta.get("characters"), 88)
        self.assertEqual(meta.get("costumes"), 194)

    def test_levels_0_to_5(self):
        missing = []
        for c in self.repo.characters:
            for ct in c.costumes:
                enhances = {row.enhance for row in ct.levels}
                if enhances != set(range(6)):
                    # allow if sp_by_level covers 6
                    if len(ct.sp_by_level) < 6:
                        missing.append(ct.costume_id)
        self.assertEqual(missing, [], f"costumes missing +0..+5: {missing[:10]}")

    def test_lookup_by_names(self):
        ch = self.repo.get_character("Lathel")
        self.assertIsNotNone(ch)
        ch2 = self.repo.get_character("拉德尔")
        self.assertIsNotNone(ch2)
        self.assertEqual(ch.character_id, ch2.character_id)
        pair = self.repo.get_costume("Lathel_1")
        self.assertIsNotNone(pair)

    def test_sp_conflict_policy(self):
        conflicts = self.repo.iter_sp_conflicts()
        self.assertEqual(len(conflicts), 4)
        botan = RuleConfig.default_botan()
        mira = RuleConfig.gamekee_variant()  # uses mira policy
        for ch, ct in conflicts:
            sp_b, src_b, w_b = resolve_sp_for_costume(ct, 0, botan)
            sp_m, src_m, w_m = resolve_sp_for_costume(ct, 0, mira)
            self.assertEqual(src_b, "bd2db")
            self.assertEqual(src_m, "mira")
            self.assertTrue(any("sp_conflict" in x for x in w_b))
            # +0 可能碰巧相同（如玄夜 mira/bd2db 均为 4）；检查全强化是否至少一档不同
            diffs = []
            for enh in range(6):
                a, _, _ = resolve_sp_for_costume(ct, enh, botan)
                b, _, _ = resolve_sp_for_costume(ct, enh, mira)
                if a != b:
                    diffs.append(enh)
            self.assertTrue(diffs, msg=f"{ct.costume_id} mira/bd2db SP sequences identical")

    def test_mira_grids_present(self):
        with_grid = 0
        for c in self.repo.characters:
            for ct in c.costumes:
                pat = ct.range.active_pattern()
                if pat and (pat.cells_expanded or pat.cells):
                    with_grid += 1
        self.assertGreater(with_grid, 100)

    def test_potentials_parsed(self):
        n = sum(1 for c in self.repo.characters for ct in c.costumes if ct.skill_potential)
        self.assertGreater(n, 10)

    def test_symbolic_hit_counts_explicit(self):
        # must not crash; returns structured list (may be empty)
        found = self.repo.symbolic_hit_counts()
        self.assertIsInstance(found, list)

    def test_summon_gaps_warned(self):
        # 3 self-destruct summons missing SP/CD
        self.assertGreaterEqual(len(self.repo.warnings), 3)


if __name__ == "__main__":
    unittest.main()
