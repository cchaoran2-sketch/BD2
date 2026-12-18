#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Brown Dust 2 Stage 06 — 战斗模拟器 / 合法性校验器 / 排轴求解器骨架。"""

from .config import ConsumedDamageZones, RuleConfig
from .damage import HitInput, calc_hit, calc_multi_hit, run_stage02_sample_values
from .gameplay import FiendHuntAdapter, GenericSandboxAdapter, GuildRaidAdapter, GameplayAdapter
from .loader import DataRepository, load_characters_json
from .simulator import CombatSimulator, SimResult
from .solver import RotationSolver, SolverConfig, SolverResult
from .validator import LegalityValidator

__all__ = [
    "RuleConfig",
    "ConsumedDamageZones",
    "HitInput",
    "calc_hit",
    "calc_multi_hit",
    "run_stage02_sample_values",
    "GameplayAdapter",
    "GenericSandboxAdapter",
    "FiendHuntAdapter",
    "GuildRaidAdapter",
    "DataRepository",
    "load_characters_json",
    "CombatSimulator",
    "SimResult",
    "LegalityValidator",
    "RotationSolver",
    "SolverConfig",
    "SolverResult",
]

__version__ = "0.6.0"
