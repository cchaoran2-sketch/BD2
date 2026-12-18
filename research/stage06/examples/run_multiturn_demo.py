#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from bd2_sim.config import RuleConfig
from bd2_sim.gameplay import GenericSandboxAdapter
from bd2_sim.loader import load_characters_json
from bd2_sim.models import ActionPlan, EnemyPart, RotationPlan, TurnPlan, UnitBuild
from bd2_sim.simulator import CombatSimulator
from bd2_sim.validator import LegalityValidator


def main() -> None:
    repo = load_characters_json()
    picks = [("Sylvia", "Sylvia_2"), ("Rou", "Rou_1"), ("Olivier", "Olivier_1"), ("Roxy", "Roxy_2"), ("Lathel", "Lathel_5")]
    party = [
        UnitBuild(character_id=cid, costume_id=ctid, enhance=0, position=(1 + i // 3, 1 + i % 3))
        for i, (cid, ctid) in enumerate(picks)
    ]
    adapter = GenericSandboxAdapter(
        max_turns=3,
        starting_sp=15,
        sp_regen_per_turn=4,
        enemies=[EnemyPart("boss_core", "Core", 2, 2, 5_000_000, 5_000_000, def_pct=0.1, is_weak_point=True)],
    )
    cfg = RuleConfig.default_botan()
    sim = CombatSimulator(repo, cfg, adapter)
    validator = LegalityValidator(repo, cfg, adapter)
    turns = [
        TurnPlan(1, tuple(ActionPlan(b.resolved_unit_id(), b.costume_id, "2-2", "boss_core") for b in party)),
        TurnPlan(2, tuple(ActionPlan(b.resolved_unit_id(), b.costume_id, "2-2", "boss_core", is_basic_attack=True) for b in party)),
        TurnPlan(3, tuple(ActionPlan(b.resolved_unit_id(), b.costume_id, "2-2", "boss_core", is_basic_attack=True) for b in party)),
    ]
    plan = RotationPlan(tuple(turns), tuple(party), "demo")
    print("valid", validator.validate(plan))
    result = sim.simulate(plan)
    print("per_turn", result.per_turn_damage)
    print("total", result.final_state.cumulative_damage)
    print("events", len(result.final_state.event_log))


if __name__ == "__main__":
    main()
