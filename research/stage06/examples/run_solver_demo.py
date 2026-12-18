#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from bd2_sim.config import RuleConfig
from bd2_sim.gameplay import GenericSandboxAdapter
from bd2_sim.loader import load_characters_json
from bd2_sim.models import EnemyPart, UnitBuild
from bd2_sim.solver import RotationSolver, SolverConfig


def main() -> None:
    repo = load_characters_json()
    party = [
        UnitBuild("Sylvia", "Sylvia_2", enhance=0),
        UnitBuild("Rou", "Rou_1", enhance=0),
        UnitBuild("Roxy", "Roxy_2", enhance=0),
    ]
    adapter = GenericSandboxAdapter(
        max_turns=2,
        starting_sp=15,
        enemies=[EnemyPart("boss_core", "Core", 2, 2, 5_000_000, 5_000_000, def_pct=0.0, is_weak_point=True)],
    )
    solver = RotationSolver(
        repo,
        party,
        RuleConfig.default_botan(),
        adapter,
        SolverConfig(max_turns=2, exact_search=True, beam_width=40, top_k=3, time_limit_ms=8000),
    )
    result = solver.solve()
    print("best", result.best_score)
    print("scores", result.scores)
    print("stats", result.stats)
    if result.plans:
        for i, turn in enumerate(result.plans[0].turns, 1):
            print("turn", i, [(a.unit_id, a.costume_id, a.is_basic_attack, a.skip) for a in turn.actions])


if __name__ == "__main__":
    main()
