"""Taxonomy package covering global subjects, education levels, difficulties, and eras."""

from openquizforge.taxonomy.difficulty import (
    DIFFICULTY_PROFILES,
    DifficultyLevel,
    DifficultyProfile,
    distribute_difficulties,
    normalize_difficulty,
)
from openquizforge.taxonomy.education_levels import (
    EDUCATION_PROFILES,
    EducationLevel,
    EducationProfile,
    normalize_education_level,
)
from openquizforge.taxonomy.subjects import (
    ALL_SUBJECTS,
    CORE_26_SUBJECTS,
    EXPANSION_9_SUBJECTS,
    ResolvedTopic,
    SubjectDefinition,
    resolve_subject,
)
from openquizforge.taxonomy.temporal import (
    EpistemicStatus,
    TemporalContext,
    classify_epistemic_status,
    validate_year_range,
)

__all__ = [
    "ALL_SUBJECTS",
    "CORE_26_SUBJECTS",
    "DIFFICULTY_PROFILES",
    "EDUCATION_PROFILES",
    "EXPANSION_9_SUBJECTS",
    "DifficultyLevel",
    "DifficultyProfile",
    "EducationLevel",
    "EducationProfile",
    "EpistemicStatus",
    "ResolvedTopic",
    "SubjectDefinition",
    "TemporalContext",
    "classify_epistemic_status",
    "distribute_difficulties",
    "normalize_difficulty",
    "normalize_education_level",
    "resolve_subject",
    "validate_year_range",
]
