"""Educational levels spanning Nursery through PhD, including O-Level and A-Level."""

from __future__ import annotations

import re
from dataclasses import dataclass
from enum import StrEnum


class EducationLevel(StrEnum):
    """Canonical educational levels supported by OpenQuizForge."""

    NURSERY = "nursery"
    KINDERGARTEN = "kindergarten"
    GRADE_1 = "grade_1"
    GRADE_2 = "grade_2"
    GRADE_3 = "grade_3"
    GRADE_4 = "grade_4"
    GRADE_5 = "grade_5"
    GRADE_6 = "grade_6"
    GRADE_7 = "grade_7"
    GRADE_8 = "grade_8"
    GRADE_9 = "grade_9"
    GRADE_10 = "grade_10"
    O_LEVEL = "o_level"
    A_LEVEL = "a_level"
    INTERMEDIATE = "intermediate"
    UNIVERSITY = "university"
    MBA = "mba"
    MASTERS = "masters"
    PHD = "phd"


@dataclass(frozen=True)
class EducationProfile:
    """Pedagogical calibration metadata for each educational level."""

    code: EducationLevel
    label: str
    band: str
    age_or_stage: str
    vocabulary_guidance: str
    command_verbs: tuple[str, ...]
    default_option_count: int
    base_time_seconds: int
    base_points: int


EDUCATION_PROFILES: dict[EducationLevel, EducationProfile] = {
    EducationLevel.NURSERY: EducationProfile(
        code=EducationLevel.NURSERY,
        label="Nursery / Pre-K",
        band="Early Childhood",
        age_or_stage="Ages 3-4",
        vocabulary_guidance="Use very short, concrete everyday sentences and playful imagery.",
        command_verbs=("count", "point to", "pick", "match", "name"),
        default_option_count=4,
        base_time_seconds=30,
        base_points=1,
    ),
    EducationLevel.KINDERGARTEN: EducationProfile(
        code=EducationLevel.KINDERGARTEN,
        label="Kindergarten (KG)",
        band="Early Childhood",
        age_or_stage="Ages 5-6",
        vocabulary_guidance="Use clear, concrete single-clause sentences with familiar everyday examples.",
        command_verbs=("identify", "count", "sort", "choose", "name"),
        default_option_count=4,
        base_time_seconds=35,
        base_points=1,
    ),
    EducationLevel.GRADE_1: EducationProfile(
        code=EducationLevel.GRADE_1,
        label="Grade 1",
        band="Primary (Grades 1-5)",
        age_or_stage="Ages 6-7",
        vocabulary_guidance="Use simple foundational vocabulary and concrete observable facts.",
        command_verbs=("identify", "add", "recognize", "match", "tell"),
        default_option_count=4,
        base_time_seconds=40,
        base_points=1,
    ),
    EducationLevel.GRADE_2: EducationProfile(
        code=EducationLevel.GRADE_2,
        label="Grade 2",
        band="Primary (Grades 1-5)",
        age_or_stage="Ages 7-8",
        vocabulary_guidance="Use plain elementary language and direct single-step reasoning.",
        command_verbs=("find", "compare", "group", "identify", "describe"),
        default_option_count=4,
        base_time_seconds=45,
        base_points=1,
    ),
    EducationLevel.GRADE_3: EducationProfile(
        code=EducationLevel.GRADE_3,
        label="Grade 3",
        band="Primary (Grades 1-5)",
        age_or_stage="Ages 8-9",
        vocabulary_guidance="Introduce core school terminology with concise context.",
        command_verbs=("describe", "calculate", "classify", "explain"),
        default_option_count=4,
        base_time_seconds=45,
        base_points=1,
    ),
    EducationLevel.GRADE_4: EducationProfile(
        code=EducationLevel.GRADE_4,
        label="Grade 4",
        band="Primary (Grades 1-5)",
        age_or_stage="Ages 9-10",
        vocabulary_guidance="Use structured upper-elementary explanations and multi-fact recall.",
        command_verbs=("explain", "calculate", "compare", "illustrate"),
        default_option_count=4,
        base_time_seconds=50,
        base_points=1,
    ),
    EducationLevel.GRADE_5: EducationProfile(
        code=EducationLevel.GRADE_5,
        label="Grade 5",
        band="Primary (Grades 1-5)",
        age_or_stage="Ages 10-11",
        vocabulary_guidance="Use standard primary-capstone vocabulary with introductory cause-and-effect.",
        command_verbs=("explain", "interpret", "solve", "contrast"),
        default_option_count=4,
        base_time_seconds=55,
        base_points=1,
    ),
    EducationLevel.GRADE_6: EducationProfile(
        code=EducationLevel.GRADE_6,
        label="Grade 6",
        band="Middle School (Grades 6-8)",
        age_or_stage="Ages 11-12",
        vocabulary_guidance="Use disciplined subject vocabulary and structured two-step reasoning.",
        command_verbs=("analyze", "solve", "distinguish", "explain"),
        default_option_count=4,
        base_time_seconds=60,
        base_points=2,
    ),
    EducationLevel.GRADE_7: EducationProfile(
        code=EducationLevel.GRADE_7,
        label="Grade 7",
        band="Middle School (Grades 6-8)",
        age_or_stage="Ages 12-13",
        vocabulary_guidance="Incorporate abstract definitions, data interpretation, and foundational principles.",
        command_verbs=("apply", "analyze", "compare", "determine"),
        default_option_count=4,
        base_time_seconds=60,
        base_points=2,
    ),
    EducationLevel.GRADE_8: EducationProfile(
        code=EducationLevel.GRADE_8,
        label="Grade 8",
        band="Middle School (Grades 6-8)",
        age_or_stage="Ages 13-14",
        vocabulary_guidance="Use pre-secondary academic prose and multi-step conceptual synthesis.",
        command_verbs=("determine", "evaluate", "deduce", "interpret"),
        default_option_count=4,
        base_time_seconds=65,
        base_points=2,
    ),
    EducationLevel.GRADE_9: EducationProfile(
        code=EducationLevel.GRADE_9,
        label="Grade 9",
        band="Secondary (Grades 9-10)",
        age_or_stage="Ages 14-15",
        vocabulary_guidance="Use high-school disciplinary language with quantitative and textual precision.",
        command_verbs=("calculate", "explain", "analyze", "justify"),
        default_option_count=4,
        base_time_seconds=70,
        base_points=2,
    ),
    EducationLevel.GRADE_10: EducationProfile(
        code=EducationLevel.GRADE_10,
        label="Grade 10",
        band="Secondary (Grades 9-10)",
        age_or_stage="Ages 15-16",
        vocabulary_guidance="Use matriculation-ready academic rigor and structured conceptual application.",
        command_verbs=("derive", "justify", "analyze", "evaluate"),
        default_option_count=4,
        base_time_seconds=75,
        base_points=2,
    ),
    EducationLevel.O_LEVEL: EducationProfile(
        code=EducationLevel.O_LEVEL,
        label="O-Level (Cambridge IGCSE / GCSE)",
        band="International Secondary",
        age_or_stage="Cambridge O-Level / IGCSE",
        vocabulary_guidance="Align with Cambridge O-Level / IGCSE syllabus precision and assessment command words.",
        command_verbs=("state", "define", "calculate", "explain", "deduce", "suggest"),
        default_option_count=4,
        base_time_seconds=75,
        base_points=2,
    ),
    EducationLevel.A_LEVEL: EducationProfile(
        code=EducationLevel.A_LEVEL,
        label="A-Level (Cambridge AS & A2)",
        band="Pre-University",
        age_or_stage="Cambridge AS / A2 Level",
        vocabulary_guidance="Use rigorous pre-university terminology, derivations, and multi-variable analysis.",
        command_verbs=("derive", "prove", "evaluate", "critically examine", "justify"),
        default_option_count=4,
        base_time_seconds=90,
        base_points=3,
    ),
    EducationLevel.INTERMEDIATE: EducationProfile(
        code=EducationLevel.INTERMEDIATE,
        label="Intermediate / Higher Secondary (Grades 11-12 / HSC / IB)",
        band="Higher Secondary",
        age_or_stage="Grades 11-12 / HSC / IB Diploma",
        vocabulary_guidance="Match Higher Secondary / IB Diploma analytical rigor across theory and applied problems.",
        command_verbs=("analyze", "derive", "compare", "evaluate", "solve"),
        default_option_count=4,
        base_time_seconds=85,
        base_points=3,
    ),
    EducationLevel.UNIVERSITY: EducationProfile(
        code=EducationLevel.UNIVERSITY,
        label="University (Undergraduate Bachelor's)",
        band="Higher Education",
        age_or_stage="BA / BSc / BEng / BBA",
        vocabulary_guidance="Use undergraduate scholarly terminology, primary theoretical models, and formal methodology.",
        command_verbs=("formulate", "critique", "prove", "synthesize", "evaluate"),
        default_option_count=4,
        base_time_seconds=100,
        base_points=4,
    ),
    EducationLevel.MBA: EducationProfile(
        code=EducationLevel.MBA,
        label="MBA (Executive & Graduate Business)",
        band="Postgraduate Professional",
        age_or_stage="Master of Business Administration",
        vocabulary_guidance="Frame around executive decision-making, trade-offs, strategic KPIs, governance, and case analysis.",
        command_verbs=("recommend", "evaluate trade-offs", "diagnose", "structure strategy", "optimize"),
        default_option_count=4,
        base_time_seconds=120,
        base_points=5,
    ),
    EducationLevel.MASTERS: EducationProfile(
        code=EducationLevel.MASTERS,
        label="Master's Degree (MA / MSc / MEng)",
        band="Postgraduate",
        age_or_stage="Graduate Master's Program",
        vocabulary_guidance="Use specialized graduate seminar discourse, empirical methodology, and literature synthesis.",
        command_verbs=("critically appraise", "synthesize", "model", "demonstrate", "evaluate"),
        default_option_count=4,
        base_time_seconds=120,
        base_points=5,
    ),
    EducationLevel.PHD: EducationProfile(
        code=EducationLevel.PHD,
        label="PhD / Doctoral & Senior Research",
        band="Doctoral",
        age_or_stage="PhD / Postdoctoral / Principal Specialist",
        vocabulary_guidance="Require doctoral-level theoretical rigor, methodological critique, boundary-condition proofs, and historiographical or research synthesis.",
        command_verbs=("critique epistemological assumptions", "prove under boundary conditions", "adjudicate competing theories", "design a rigorous methodology"),
        default_option_count=4,
        base_time_seconds=150,
        base_points=6,
    ),
}

_EDUCATION_ALIASES: dict[str, EducationLevel] = {
    "nursery": EducationLevel.NURSERY,
    "prek": EducationLevel.NURSERY,
    "pre k": EducationLevel.NURSERY,
    "preschool": EducationLevel.NURSERY,
    "kg": EducationLevel.KINDERGARTEN,
    "kindergarten": EducationLevel.KINDERGARTEN,
    "grade 1": EducationLevel.GRADE_1,
    "class 1": EducationLevel.GRADE_1,
    "g1": EducationLevel.GRADE_1,
    "grade 2": EducationLevel.GRADE_2,
    "class 2": EducationLevel.GRADE_2,
    "g2": EducationLevel.GRADE_2,
    "grade 3": EducationLevel.GRADE_3,
    "class 3": EducationLevel.GRADE_3,
    "g3": EducationLevel.GRADE_3,
    "grade 4": EducationLevel.GRADE_4,
    "class 4": EducationLevel.GRADE_4,
    "g4": EducationLevel.GRADE_4,
    "grade 5": EducationLevel.GRADE_5,
    "class 5": EducationLevel.GRADE_5,
    "g5": EducationLevel.GRADE_5,
    "grade 6": EducationLevel.GRADE_6,
    "class 6": EducationLevel.GRADE_6,
    "g6": EducationLevel.GRADE_6,
    "grade 7": EducationLevel.GRADE_7,
    "class 7": EducationLevel.GRADE_7,
    "g7": EducationLevel.GRADE_7,
    "grade 8": EducationLevel.GRADE_8,
    "class 8": EducationLevel.GRADE_8,
    "g8": EducationLevel.GRADE_8,
    "grade 9": EducationLevel.GRADE_9,
    "class 9": EducationLevel.GRADE_9,
    "g9": EducationLevel.GRADE_9,
    "grade 10": EducationLevel.GRADE_10,
    "class 10": EducationLevel.GRADE_10,
    "g10": EducationLevel.GRADE_10,
    "matric": EducationLevel.GRADE_10,
    "ssc": EducationLevel.GRADE_10,
    "o level": EducationLevel.O_LEVEL,
    "olevel": EducationLevel.O_LEVEL,
    "igcse": EducationLevel.O_LEVEL,
    "gcse": EducationLevel.O_LEVEL,
    "a level": EducationLevel.A_LEVEL,
    "alevel": EducationLevel.A_LEVEL,
    "as level": EducationLevel.A_LEVEL,
    "a2 level": EducationLevel.A_LEVEL,
    "intermediate": EducationLevel.INTERMEDIATE,
    "higher secondary": EducationLevel.INTERMEDIATE,
    "hsc": EducationLevel.INTERMEDIATE,
    "grade 11": EducationLevel.INTERMEDIATE,
    "grade 12": EducationLevel.INTERMEDIATE,
    "ib": EducationLevel.INTERMEDIATE,
    "ib diploma": EducationLevel.INTERMEDIATE,
    "university": EducationLevel.UNIVERSITY,
    "undergrad": EducationLevel.UNIVERSITY,
    "undergraduate": EducationLevel.UNIVERSITY,
    "bachelors": EducationLevel.UNIVERSITY,
    "bachelor": EducationLevel.UNIVERSITY,
    "college": EducationLevel.UNIVERSITY,
    "mba": EducationLevel.MBA,
    "executive mba": EducationLevel.MBA,
    "masters": EducationLevel.MASTERS,
    "master": EducationLevel.MASTERS,
    "postgraduate": EducationLevel.MASTERS,
    "graduate": EducationLevel.MASTERS,
    "msc": EducationLevel.MASTERS,
    "phd": EducationLevel.PHD,
    "ph d": EducationLevel.PHD,
    "doctoral": EducationLevel.PHD,
    "doctorate": EducationLevel.PHD,
    "postdoc": EducationLevel.PHD,
}


def normalize_education_level(value: str | EducationLevel) -> EducationLevel:
    """Normalize user-supplied education level strings into a canonical EducationLevel."""
    if isinstance(value, EducationLevel):
        return value
    cleaned = re.sub(r"[^a-z0-9]+", " ", value.strip().lower()).strip()
    if cleaned in _EDUCATION_ALIASES:
        return _EDUCATION_ALIASES[cleaned]
    for level in EducationLevel:
        if cleaned == level.value.replace("_", " "):
            return level
    valid = ", ".join(level.value for level in EducationLevel)
    raise ValueError(f"Unsupported education_level '{value}'. Supported values: {valid}")
