#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import unittest

from bd2_sim.config import RuleConfig
from bd2_sim.damage import guaranteed_crit_by_weakness_chain
from bd2_sim.gameplay import GenericSandboxAdapter
from bd2_sim.loader import load_characters_json
from bd2_sim.models import ActionPlan, EnemyPart, RotationPlan, TurnPlan, UnitBuild
from bd2_sim.simulator import CombatSimulator
from bd2_sim.solver import RotationSolver, SolverConfig
from bd2_sim.validator import LegalityValidator


def _party5(repo):
    """Pick 5 real costumes with low SP for sandbox tests (explicit +0, no fabricated gear)."""
    picks = [
        ("Sylvia", "Sylvia_2"),
        ("Rou", "Rou_1"),
        ("Olivier", "Olivier_1"),
        ("Roxy", "Roxy_2"),
        ("Lathel", "Lathel_5"),
    ]
    party = []
    for i, (cid, ctid) in enumerate(picks):
        ch = repo.get_character(cid)
        assert ch is not None, cid
        pair = repo.get_costume(ctid)
        assert pair is not None, ctid
        party.append(
            UnitBuild(
                character_id=ch.character_id,
                costume_id=ctid,
                enhance=0,
                position=(1 + i // 3, 1 + i % 3),
            )
        )
    return party


class TestConfirmedRules(unittest.TestCase):
    def test_weakness_chain_t5(self):
        cfg = RuleConfig.default_botan()
        self.assertFalse(guaranteed_crit_by_weakness_chain(3, cfg))
        self.assertTrue(guaranteed_crit_by_weakness_chain(4, cfg))

    def test_config_confirmed_defaults(self):
        cfg = RuleConfig.default_botan()
        self.assertFalse(cfg.sp_recovered_same_turn_usable)
        self.assertFalse(cfg.reposition_before_enemy_turn)
        self.assertTrue(cfg.sp_overflow_lost)
        self.assertTrue(cfg.preemptive_enters_cd)
        self.assertTrue(cfg.different_costume_same_buff_stacks)
        self.assertEqual(cfg.effect_order, "buff_before_debuff")

    def test_serialization(self):
        cfg = RuleConfig.gamekee_variant()
        d = cfg.to_dict()
        cfg2 = RuleConfig.from_dict(d)
        self.assertEqual(cfg2.t1_elemental_resist, 0.25)
        self.assertEqual(cfg2.t2_rounding_mode, "gamekee_step_floor")
        self.assertEqual(cfg2.sp_conflict_policy, "mira")


class TestValidator(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.repo = load_characters_json()
        cls.party = _party5(cls.repo)
        cls.adapter = GenericSandboxAdapter(max_turns=5, starting_sp=2, sp_regen_per_turn=2, sp_cap=20)
        cls.validator = LegalityValidator(cls.repo, RuleConfig.default_botan(), cls.adapter)

    def test_sp_deficit(self):
        # Lathel_5 +0 SP is 3, starting SP 2 -> deficit if only that action
        plan = RotationPlan(
            party=tuple(self.party),
            turns=(
                TurnPlan(
                    turn_index=1,
                    actions=(
                        ActionPlan(
                            unit_id=self.party[4].resolved_unit_id(),
                            costume_id=self.party[4].costume_id,
                            target_cell="2-2",
                            target_part_id="boss_core",
                        ),
                    ),
                ),
            ),
        )
        res = self.validator.validate(plan)
        self.assertFalse(res.valid)
        self.assertTrue(any(v.rule_code == "SP_DEFICIT" for v in res.violations))

    def test_same_turn_pending_sp_not_usable(self):
        # starting 2, regen 2 goes to pending; cannot use 4 in same turn
        # pick a costume costing 4 if available via conflict; else use multiple actions
        adapter = GenericSandboxAdapter(max_turns=2, starting_sp=3, sp_regen_per_turn=10, sp_cap=20)
        v = LegalityValidator(self.repo, RuleConfig.default_botan(), adapter)
        # two skills costing 2 each would need 4; only 3 available (pending 10 unused)
        u0, u1 = self.party[1], self.party[2]  # Rou SP2, Olivier SP2
        plan = RotationPlan(
            party=tuple(self.party),
            turns=(
                TurnPlan(
                    turn_index=1,
                    actions=(
                        ActionPlan(unit_id=u0.resolved_unit_id(), costume_id=u0.costume_id, target_cell="2-2", target_part_id="boss_core"),
                        ActionPlan(unit_id=u1.resolved_unit_id(), costume_id=u1.costume_id, target_cell="2-2", target_part_id="boss_core"),
                    ),
                ),
            ),
        )
        res = v.validate(plan)
        self.assertFalse(res.valid)
        self.assertTrue(any(v.rule_code == "SP_DEFICIT" for v in res.violations))

    def test_cd_violation(self):
        adapter = GenericSandboxAdapter(max_turns=3, starting_sp=20, sp_regen_per_turn=4)
        v = LegalityValidator(self.repo, RuleConfig.default_botan(), adapter)
        u = self.party[1]  # Rou_1 CD 3
        act = ActionPlan(unit_id=u.resolved_unit_id(), costume_id=u.costume_id, target_cell="2-2", target_part_id="boss_core")
        plan = RotationPlan(
            party=tuple(self.party),
            turns=(
                TurnPlan(turn_index=1, actions=(act,)),
                TurnPlan(turn_index=2, actions=(act,)),
            ),
        )
        res = v.validate(plan)
        self.assertFalse(res.valid)
        self.assertTrue(any(v.rule_code == "CD_ACTIVE" for v in res.violations))

    def test_invalid_costume(self):
        bad = UnitBuild(character_id="Lathel", costume_id="NOT_A_COSTUME", enhance=0)
        plan = RotationPlan(
            party=(bad,),
            turns=(TurnPlan(turn_index=1, actions=(ActionPlan(unit_id="Lathel", costume_id="NOT_A_COSTUME", skip=True),)),),
        )
        res = self.validator.validate(plan)
        self.assertFalse(res.valid)
        self.assertTrue(any(v.rule_code == "COSTUME_NOT_OWNED" for v in res.violations))

    def test_reposition_before_enemy(self):
        adapter = GenericSandboxAdapter(max_turns=2, starting_sp=10)
        v = LegalityValidator(self.repo, RuleConfig.default_botan(), adapter)
        plan = RotationPlan(
            party=tuple(self.party),
            turns=(
                TurnPlan(
                    turn_index=1,
                    actions=(ActionPlan(unit_id=self.party[0].resolved_unit_id(), costume_id=self.party[0].costume_id, skip=True),),
                    formation=(("__before_enemy__", 1, 1),),
                ),
            ),
        )
        res = v.validate(plan)
        self.assertFalse(res.valid)
        self.assertTrue(any(v.rule_code == "REPOSITION_BEFORE_ENEMY" for v in res.violations))

    def test_target_oob(self):
        adapter = GenericSandboxAdapter(max_turns=2, starting_sp=20)
        v = LegalityValidator(self.repo, RuleConfig.default_botan(), adapter)
        u = self.party[0]
        plan = RotationPlan(
            party=tuple(self.party),
            turns=(
                TurnPlan(
                    turn_index=1,
                    actions=(ActionPlan(unit_id=u.resolved_unit_id(), costume_id=u.costume_id, target_cell="9-9", target_part_id="boss_core"),),
                ),
            ),
        )
        res = v.validate(plan)
        self.assertFalse(res.valid)
        self.assertTrue(any(v.rule_code == "TARGET_OOB" for v in res.violations))


class TestSimulatorMultiTurn(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.repo = load_characters_json()
        cls.party = _party5(cls.repo)

    def test_five_unit_multi_turn(self):
        adapter = GenericSandboxAdapter(
            max_turns=3,
            starting_sp=15,
            sp_regen_per_turn=4,
            sp_cap=20,
            enemies=[
                EnemyPart(
                    part_id="boss_core",
                    name="Core",
                    row=2,
                    col=2,
                    hp=5_000_000,
                    max_hp=5_000_000,
                    def_pct=0.1,
                    is_weak_point=True,
                    element="暗",
                )
            ],
        )
        cfg = RuleConfig.default_botan()
        sim = CombatSimulator(self.repo, cfg, adapter)
        validator = LegalityValidator(self.repo, cfg, adapter)

        turns = []
        for t in range(1, 4):
            actions = []
            for b in self.party:
                actions.append(
                    ActionPlan(
                        unit_id=b.resolved_unit_id(),
                        costume_id=b.costume_id,
                        target_cell="2-2",
                        target_part_id="boss_core",
                    )
                )
            turns.append(TurnPlan(turn_index=t, actions=tuple(actions)))
        plan = RotationPlan(turns=tuple(turns), party=tuple(self.party), label="5u-3t")

        # First turn may be legal; later turns may violate CD — build a safer plan:
        # turn1 all skills, turn2 basics, turn3 skills again if CD allows
        safe_turns = [
            TurnPlan(
                turn_index=1,
                actions=tuple(
                    ActionPlan(unit_id=b.resolved_unit_id(), costume_id=b.costume_id, target_cell="2-2", target_part_id="boss_core")
                    for b in self.party
                ),
            ),
            TurnPlan(
                turn_index=2,
                actions=tuple(
                    ActionPlan(
                        unit_id=b.resolved_unit_id(),
                        costume_id=b.costume_id,
                        is_basic_attack=True,
                        target_cell="2-2",
                        target_part_id="boss_core",
                    )
                    for b in self.party
                ),
            ),
            TurnPlan(
                turn_index=3,
                actions=tuple(
                    ActionPlan(
                        unit_id=b.resolved_unit_id(),
                        costume_id=b.costume_id,
                        is_basic_attack=True,
                        target_cell="2-2",
                        target_part_id="boss_core",
                    )
                    for b in self.party
                ),
            ),
        ]
        plan = RotationPlan(turns=tuple(safe_turns), party=tuple(self.party), label="5u-safe")
        vr = validator.validate(plan)
        self.assertTrue(vr.valid, msg=str(vr.violations))
        result = sim.simulate(plan)
        self.assertEqual(len(result.per_turn_damage), 3)
        self.assertGreater(sum(result.per_turn_damage), 0)
        self.assertGreater(result.final_state.cumulative_damage, 0)
        self.assertTrue(any(e.kind == "sp_regen_pending" for e in result.final_state.event_log))

    def test_sp_overflow_lost_event(self):
        adapter = GenericSandboxAdapter(max_turns=1, starting_sp=20, sp_regen_per_turn=5, sp_cap=20)
        sim = CombatSimulator(self.repo, RuleConfig.default_botan(), adapter)
        plan = RotationPlan(
            party=tuple(self.party[:1]),
            turns=(TurnPlan(turn_index=1, actions=(ActionPlan(unit_id=self.party[0].resolved_unit_id(), costume_id=self.party[0].costume_id, skip=True),)),),
        )
        # pending regen won't overflow current yet; force high sp by custom state path:
        state = sim.build_initial_state(plan.party)
        state.sp = 20
        state.pending_sp = 5
        # credit
        sim._credit_pending_sp(state)
        # after credit 25 -> cap 20 lost 5, then regen goes pending
        self.assertEqual(state.sp, 20)
        self.assertTrue(any(e.kind == "sp_overflow" for e in state.event_log))


class TestSolver(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.repo = load_characters_json()
        # smaller party for search
        cls.party = _party5(cls.repo)[:3]

    def test_solver_finds_legal_better_than_all_basic(self):
        adapter = GenericSandboxAdapter(
            max_turns=2,
            starting_sp=15,
            sp_regen_per_turn=4,
            enemies=[
                EnemyPart(
                    part_id="boss_core",
                    name="Core",
                    row=2,
                    col=2,
                    hp=5_000_000,
                    max_hp=5_000_000,
                    def_pct=0.0,
                    is_weak_point=True,
                )
            ],
        )
        cfg = RuleConfig.default_botan()
        solver = RotationSolver(
            self.repo,
            self.party,
            cfg,
            adapter,
            SolverConfig(max_turns=2, beam_width=30, top_k=3, exact_search=True, use_role_ordering=True, time_limit_ms=8000),
        )
        result = solver.solve()
        self.assertGreater(len(result.plans), 0)
        self.assertGreater(result.best_score, 0)
        # validate best
        v = LegalityValidator(self.repo, cfg, adapter)
        self.assertTrue(v.validate(result.plans[0]).valid)

        # naive all-basic baseline
        sim = CombatSimulator(self.repo, cfg, adapter)
        basic_turns = []
        for t in range(1, 3):
            basic_turns.append(
                TurnPlan(
                    turn_index=t,
                    actions=tuple(
                        ActionPlan(
                            unit_id=b.resolved_unit_id(),
                            costume_id=b.costume_id,
                            is_basic_attack=True,
                            target_cell="2-2",
                            target_part_id="boss_core",
                        )
                        for b in self.party
                    ),
                )
            )
        baseline = sim.simulate(RotationPlan(turns=tuple(basic_turns), party=tuple(self.party)))
        baseline_score = sum(baseline.per_turn_damage)
        self.assertGreaterEqual(result.best_score, baseline_score)


if __name__ == "__main__":
    unittest.main()
