"""Tests for taxonomy (35 global subjects, education levels, 4 difficulties, 1700-2027 temporal) and schemas."""

from __future__ import annotations

from datetime import UTC, datetime

import pytest
from pydantic import ValidationError

from openquizforge.models.schemas import (
    EpistemicStatus,
    GenerateQuizRequest,
    OptionItem,
    PDFExportRequest,
    QuestionItem,
    QuestionType,
    QuizPackage,
    TimePeriodMeta,
)
from openquizforge.taxonomy.difficulty import (
    DIFFICULTY_PROFILES,
    DifficultyLevel,
    distribute_difficulties,
    normalize_difficulty,
)
from openquizforge.taxonomy.education_levels import (
    EDUCATION_PROFILES,
    EducationLevel,
    normalize_education_level,
)
from openquizforge.taxonomy.subjects import (
    ALL_SUBJECTS,
    CORE_26_SUBJECTS,
    EXPANSION_9_SUBJECTS,
    ResolvedTopic,
    resolve_subject,
)
from openquizforge.taxonomy.temporal import (
    TemporalContext,
    classify_epistemic_status,
    validate_year_range,
)


def test_core_26_and_expansion_9_subjects_exist():
    assert len(CORE_26_SUBJECTS) == 26
    assert len(EXPANSION_9_SUBJECTS) == 9
    assert len(ALL_SUBJECTS) == 35
    assert all(s.is_core_26 for s in CORE_26_SUBJECTS)
    assert all(not s.is_core_26 for s in EXPANSION_9_SUBJECTS)

    expected_core_names = {
        "Mathematics",
        "English / Language Arts",
        "Science",
        "History / Social Studies",
        "Geography",
        "Art",
        "Music",
        "Drama / Theatre",
        "Dance",
        "Creative Writing",
        "Physical Education (P.E.)",
        "Health Education",
        "Foreign Languages",
        "Linguistics / Language Studies",
        "Computer Science / IT",
        "Business and Economics",
        "Journalism / Media Studies",
        "Architecture / Design",
        "Psychology",
        "Sociology",
        "Anthropology",
        "Philosophy",
        "Environmental Studies",
        "Astronomy",
        "Home Economics / Life Skills",
        "Religious Studies / Ethics",
    }
    actual_core_names = {s.name for s in CORE_26_SUBJECTS}
    assert actual_core_names == expected_core_names

    # Verify exact core subtopics for key categories (immutable tuples)
    by_slug = {s.slug: s for s in ALL_SUBJECTS}
    assert by_slug["mathematics"].subtopics == (
        "Arithmetic",
        "Algebra",
        "Geometry",
        "Calculus",
        "Statistics",
    )
    assert by_slug["foreign_languages"].subtopics == (
        "French",
        "Spanish",
        "German",
        "Chinese",
        "Latin",
        "Greek",
    )
    assert by_slug["religious_studies_ethics"].subtopics == (
        "Comparative Religion",
        "Moral Philosophy",
    )


def test_resolve_subject_aliases_and_custom_world_topics():
    math = resolve_subject("Math", subtopic="Calculus")
    assert isinstance(math, ResolvedTopic)
    assert math.slug == "mathematics"
    assert math.display_name == "Mathematics"
    assert math.subtopic == "Calculus"
    assert math.is_custom is False

    pe = resolve_subject("P.E.")
    assert pe.slug == "physical_education"
    assert pe.is_custom is False

    custom = resolve_subject("Quantum Computing in Southeast Asia")
    assert custom.is_custom is True
    assert custom.slug == "custom"
    assert custom.display_name == "Quantum Computing in Southeast Asia"
    assert custom.subtopic == "General"

    custom_with_sub = resolve_subject(
        "Mathematics",
        subtopic="Algebra",
        custom_topic="Islamic Golden Age Al-Jabr",
    )
    assert custom_with_sub.slug == "mathematics"
    assert custom_with_sub.custom_topic == "Islamic Golden Age Al-Jabr"


def test_education_levels_cover_nursery_to_phd_and_o_a_levels():
    assert len(EDUCATION_PROFILES) >= 18
    assert normalize_education_level("Nursery") == EducationLevel.NURSERY
    assert normalize_education_level("Pre-K") == EducationLevel.NURSERY
    assert normalize_education_level("Kindergarten") == EducationLevel.KINDERGARTEN
    assert normalize_education_level("Grade 1") == EducationLevel.GRADE_1
    assert normalize_education_level("Grade 10") == EducationLevel.GRADE_10
    assert normalize_education_level("O-Level") == EducationLevel.O_LEVEL
    assert normalize_education_level("IGCSE") == EducationLevel.O_LEVEL
    assert normalize_education_level("A-Level") == EducationLevel.A_LEVEL
    assert normalize_education_level("Higher Secondary") == EducationLevel.INTERMEDIATE
    assert normalize_education_level("Intermediate") == EducationLevel.INTERMEDIATE
    assert normalize_education_level("University") == EducationLevel.UNIVERSITY
    assert normalize_education_level("MBA") == EducationLevel.MBA
    assert normalize_education_level("Masters") == EducationLevel.MASTERS
    assert normalize_education_level("PhD") == EducationLevel.PHD

    with pytest.raises(ValueError):
        normalize_education_level("Nonexistent Alien Degree")


def test_four_difficulty_tiers_and_all_four_distribution():
    assert list(DifficultyLevel) == [
        DifficultyLevel.ENTRY,
        DifficultyLevel.INTERMEDIATE,
        DifficultyLevel.ADVANCED,
        DifficultyLevel.EXPERT,
    ]
    assert set(DIFFICULTY_PROFILES.keys()) == set(DifficultyLevel)

    assert normalize_difficulty("Entry-Level") == DifficultyLevel.ENTRY
    assert normalize_difficulty("Senior") == DifficultyLevel.EXPERT

    dist_8 = distribute_difficulties("all_four", count=8)
    assert len(dist_8) == 8
    for tier in DifficultyLevel:
        assert dist_8.count(tier) == 2

    dist_4 = distribute_difficulties("all_four", count=4)
    assert dist_4 == [
        DifficultyLevel.ENTRY,
        DifficultyLevel.INTERMEDIATE,
        DifficultyLevel.ADVANCED,
        DifficultyLevel.EXPERT,
    ]

    dist_single = distribute_difficulties("advanced", count=3)
    assert dist_single == [DifficultyLevel.ADVANCED] * 3


def test_temporal_range_1700_to_2027_and_epistemic_classification():
    ctx = TemporalContext.from_range(1701, 2027)
    assert ctx.year_start == 1701
    assert ctx.year_end == 2027
    assert ctx.label == "1701-2027"

    assert validate_year_range(1700, 1800) == (1700, 1800)

    with pytest.raises(ValueError):
        validate_year_range(2020, 1990)

    with pytest.raises(ValueError):
        validate_year_range(1701, 2030)

    assert classify_epistemic_status(1776) == EpistemicStatus.HISTORICAL_VERIFIED
    assert classify_epistemic_status(2024) == EpistemicStatus.HISTORICAL_VERIFIED
    assert classify_epistemic_status(2025) == EpistemicStatus.CONTEMPORARY_VERIFIED
    assert classify_epistemic_status(2026) == EpistemicStatus.CONTEMPORARY_VERIFIED
    assert classify_epistemic_status(2027, is_scheduled_event=True) == EpistemicStatus.SCHEDULED_2027
    assert (
        classify_epistemic_status(2027, is_scheduled_event=False)
        == EpistemicStatus.ANALYTICAL_PROJECTION_2027
    )


def test_pydantic_request_and_package_schemas():
    req = GenerateQuizRequest(
        subject="Mathematics",
        subtopic="Calculus",
        education_level="A-Level",
        difficulty="all_four",
        count=8,
        year_start=1701,
        year_end=2027,
        region="United Kingdom",
        language="en",
    )
    assert req.resolved_education_level == EducationLevel.A_LEVEL
    assert req.count == 8

    with pytest.raises(ValidationError):
        GenerateQuizRequest(subject="Science", year_start=2025, year_end=2020)

    with pytest.raises(ValidationError):
        GenerateQuizRequest(subject="Science", year_end=2035)

    with pytest.raises(ValidationError):
        GenerateQuizRequest(subject="Science", count=0)

    item = QuestionItem(
        id="q-1",
        content_hash="abc123",
        subject="Mathematics",
        subtopic="Calculus",
        education_level=EducationLevel.A_LEVEL,
        difficulty=DifficultyLevel.ADVANCED,
        bloom_level="Analyze & Evaluate",
        question_type=QuestionType.MCQ_SINGLE,
        region="Global",
        language="en",
        time_period=TimePeriodMeta(
            year_or_range="1701-2027",
            focus_year=1715,
            epistemic_status=EpistemicStatus.HISTORICAL_VERIFIED,
        ),
        question_text="What is d/dx of x^3?",
        options=[
            OptionItem(label="A", text="3x^2"),
            OptionItem(label="B", text="x^2", misconception_note="Dropped exponent factor"),
            OptionItem(label="C", text="3x^3", misconception_note="Forgot to reduce power"),
            OptionItem(label="D", text="x^4/4", misconception_note="Integrated instead of differentiating"),
        ],
        correct_answer="A",
        canonical_answer_text="3x^2",
        explanation="By the power rule, d/dx(x^n) = n*x^(n-1), so d/dx(x^3) = 3x^2.",
        points=2,
        estimated_time_seconds=90,
        tags=["mathematics", "calculus", "a_level"],
    )
    pkg = QuizPackage(
        quiz_id="quiz-1",
        title="A-Level Calculus Quiz",
        created_at=datetime.now(UTC),
        subject="Mathematics",
        subtopic="Calculus",
        education_level=EducationLevel.A_LEVEL,
        difficulty_summary={"advanced": 1},
        year_range="1701-2027",
        region="Global",
        language="en",
        total_questions=1,
        total_points=2,
        estimated_duration_minutes=2,
        provider_used="offline",
        questions=[item],
    )
    assert pkg.total_questions == 1
    assert pkg.questions[0].correct_answer == "A"
    assert str(DifficultyLevel.ENTRY) == "entry"
    assert str(EducationLevel.A_LEVEL) == "a_level"

    # Reject invalid provider / difficulty and non-XOR PDFExportRequest
    with pytest.raises(ValidationError):
        GenerateQuizRequest(subject="Science", provider="bogus")
    with pytest.raises(ValidationError):
        GenerateQuizRequest(subject="Science", difficulty="impossible")
    with pytest.raises(ValidationError):
        PDFExportRequest(quiz=pkg, generate_request=req)
