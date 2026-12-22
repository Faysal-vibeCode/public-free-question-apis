"""Four difficulty tiers (entry, intermediate, advanced, expert) and Bloom taxonomy mapping."""

from __future__ import annotations

import re
from dataclasses import dataclass
from enum import StrEnum


class DifficultyLevel(StrEnum):
    """Canonical four difficulty tiers."""

    ENTRY = "entry"
    INTERMEDIATE = "intermediate"
    ADVANCED = "advanced"
    EXPERT = "expert"


@dataclass(frozen=True)
class DifficultyProfile:
    """Pedagogical and scoring specification for a difficulty tier."""

    code: DifficultyLevel
    label: str
    bloom_level: str
    cognitive_focus: str
    point_multiplier: float
    time_multiplier: float


DIFFICULTY_PROFILES: dict[DifficultyLevel, DifficultyProfile] = {
    DifficultyLevel.ENTRY: DifficultyProfile(
        code=DifficultyLevel.ENTRY,
        label="Entry-Level / Foundational",
        bloom_level="Remember & Understand",
        cognitive_focus="Direct recall, core definitions, recognition of fundamental principles.",
        point_multiplier=1.0,
        time_multiplier=1.0,
    ),
    DifficultyLevel.INTERMEDIATE: DifficultyProfile(
        code=DifficultyLevel.INTERMEDIATE,
        label="Intermediate / Standard",
        bloom_level="Apply",
        cognitive_focus="Applied problem solving, multi-step procedures, standard contextual interpretation.",
        point_multiplier=1.5,
        time_multiplier=1.4,
    ),
    DifficultyLevel.ADVANCED: DifficultyProfile(
        code=DifficultyLevel.ADVANCED,
        label="Advanced / Proficient",
        bloom_level="Analyze & Evaluate",
        cognitive_focus="Cross-concept analysis, edge-case evaluation, diagnostic comparison, non-obvious synthesis.",
        point_multiplier=2.0,
        time_multiplier=2.0,
    ),
    DifficultyLevel.EXPERT: DifficultyProfile(
        code=DifficultyLevel.EXPERT,
        label="Expert / Senior",
        bloom_level="Evaluate & Create",
        cognitive_focus="Senior/research-grade synthesis, competing paradigm critique, proof or executive trade-offs under ambiguity.",
        point_multiplier=3.0,
        time_multiplier=2.8,
    ),
}

_DIFFICULTY_ALIASES: dict[str, DifficultyLevel] = {
    "entry": DifficultyLevel.ENTRY,
    "entry level": DifficultyLevel.ENTRY,
    "beginner": DifficultyLevel.ENTRY,
    "easy": DifficultyLevel.ENTRY,
    "foundational": DifficultyLevel.ENTRY,
    "basic": DifficultyLevel.ENTRY,
    "level 1": DifficultyLevel.ENTRY,
    "1": DifficultyLevel.ENTRY,
    "intermediate": DifficultyLevel.INTERMEDIATE,
    "medium": DifficultyLevel.INTERMEDIATE,
    "standard": DifficultyLevel.INTERMEDIATE,
    "level 2": DifficultyLevel.INTERMEDIATE,
    "2": DifficultyLevel.INTERMEDIATE,
    "advanced": DifficultyLevel.ADVANCED,
    "hard": DifficultyLevel.ADVANCED,
    "proficient": DifficultyLevel.ADVANCED,
    "level 3": DifficultyLevel.ADVANCED,
    "3": DifficultyLevel.ADVANCED,
    "expert": DifficultyLevel.EXPERT,
    "senior": DifficultyLevel.EXPERT,
    "mastery": DifficultyLevel.EXPERT,
    "research": DifficultyLevel.EXPERT,
    "level 4": DifficultyLevel.EXPERT,
    "4": DifficultyLevel.EXPERT,
}

ALL_FOUR_ALIASES = {"all_four", "all four", "all", "mixed", "balanced", "all 4"}


def normalize_difficulty(value: str | DifficultyLevel) -> DifficultyLevel:
    """Normalize difficulty string or enum into a canonical DifficultyLevel."""
    if isinstance(value, DifficultyLevel):
        return value
    cleaned = re.sub(r"[^a-z0-9]+", " ", value.strip().lower()).strip()
    if cleaned in _DIFFICULTY_ALIASES:
        return _DIFFICULTY_ALIASES[cleaned]
    valid = ", ".join([d.value for d in DifficultyLevel] + ["all_four"])
    raise ValueError(f"Unsupported difficulty '{value}'. Supported values: {valid}")


def distribute_difficulties(difficulty: str | DifficultyLevel, count: int) -> list[DifficultyLevel]:
    """Return an ordered list of DifficultyLevel assignments for a quiz batch."""
    if count < 1:
        raise ValueError("count must be >= 1")

    if isinstance(difficulty, str):
        cleaned = re.sub(r"[^a-z0-9]+", " ", difficulty.strip().lower()).strip()
        if cleaned in ALL_FOUR_ALIASES:
            tiers = list(DifficultyLevel)
            return [tiers[i % len(tiers)] for i in range(count)]

    single = normalize_difficulty(difficulty)
    return [single] * count
