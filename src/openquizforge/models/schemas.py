"""Core Pydantic v2 request, response, question, and export schemas."""

from __future__ import annotations

from datetime import UTC, datetime
from enum import StrEnum

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from openquizforge.taxonomy.difficulty import DifficultyLevel, distribute_difficulties
from openquizforge.taxonomy.education_levels import EducationLevel, normalize_education_level
from openquizforge.taxonomy.temporal import (
    DEFAULT_START_YEAR,
    MAX_SUPPORTED_YEAR,
    MIN_SUPPORTED_YEAR,
    EpistemicStatus,
    validate_year_range,
)


VALID_PROVIDERS = frozenset({"auto", "offline", "openai", "ollama", "anthropic", "gemini"})


class QuestionType(StrEnum):
    """Supported assessment question formats."""

    MCQ_SINGLE = "mcq_single"
    MCQ_MULTI = "mcq_multi"
    TRUE_FALSE = "true_false"
    FILL_IN_BLANK = "fill_in_blank"
    SHORT_ANSWER = "short_answer"
    WORKED_CALCULATION = "worked_calculation"
    CASE_STUDY = "case_study"


class PDFExportMode(StrEnum):
    """Supported PDF rendering layouts."""

    STUDENT_QUIZ = "student_quiz"
    ANSWER_KEY = "answer_key"
    COMBINED_BOOKLET = "combined_booklet"


class OptionItem(BaseModel):
    """Single answer option for choice-based questions."""

    model_config = ConfigDict(extra="forbid")

    label: str = Field(..., min_length=1, max_length=4)
    text: str = Field(..., min_length=1)
    misconception_note: str | None = None


class TimePeriodMeta(BaseModel):
    """Temporal grounding and epistemic classification attached to every question."""

    model_config = ConfigDict(extra="forbid")

    year_or_range: str = Field(..., min_length=4)
    focus_year: int = Field(..., ge=MIN_SUPPORTED_YEAR, le=MAX_SUPPORTED_YEAR)
    epistemic_status: EpistemicStatus


class QuestionItem(BaseModel):
    """Canonical validated question object with verified answer and explanation."""

    model_config = ConfigDict(extra="forbid")

    id: str = Field(..., min_length=1)
    content_hash: str = Field(..., min_length=6)
    subject: str = Field(..., min_length=1)
    subtopic: str = Field(..., min_length=1)
    education_level: EducationLevel
    difficulty: DifficultyLevel
    bloom_level: str = Field(..., min_length=1)
    question_type: QuestionType
    region: str = Field(default="Global", min_length=1)
    language: str = Field(default="en", min_length=2, max_length=16)
    time_period: TimePeriodMeta
    question_text: str = Field(..., min_length=5)
    options: list[OptionItem] = Field(default_factory=list)
    correct_answer: str = Field(..., min_length=1)
    canonical_answer_text: str = Field(..., min_length=1)
    explanation: str = Field(..., min_length=5)
    points: int = Field(..., ge=1)
    estimated_time_seconds: int = Field(..., ge=10)
    tags: list[str] = Field(default_factory=list)


class GenerateQuizRequest(BaseModel):
    """Input payload for generating a calibrated quiz package."""

    model_config = ConfigDict(extra="forbid")

    subject: str = Field(..., min_length=1, description="One of 35 built-in subjects or any global topic.")
    subtopic: str | None = Field(default=None, description="Optional subtopic within the subject.")
    custom_topic: str | None = Field(default=None, description="Optional specialized global or local focus topic.")
    education_level: str = Field(
        default="university",
        description="Nursery through PhD, including o_level, a_level, intermediate, and mba.",
    )
    difficulty: str = Field(
        default="all_four",
        description="entry, intermediate, advanced, expert, or all_four.",
    )
    question_types: list[QuestionType] = Field(
        default_factory=lambda: [QuestionType.MCQ_SINGLE],
        min_length=1,
    )
    count: int = Field(default=4, ge=1, le=100)
    year_start: int = Field(default=DEFAULT_START_YEAR, ge=MIN_SUPPORTED_YEAR, le=MAX_SUPPORTED_YEAR)
    year_end: int = Field(default=MAX_SUPPORTED_YEAR, ge=MIN_SUPPORTED_YEAR, le=MAX_SUPPORTED_YEAR)
    region: str = Field(default="Global", min_length=1)
    language: str = Field(default="en", min_length=2, max_length=16)
    provider: str = Field(
        default="auto",
        description="auto, offline, openai, ollama, anthropic, or gemini.",
    )
    seed: int | None = Field(default=None, description="Optional seed for reproducible generation and shuffling.")
    save_to_bank: bool = Field(default=True)
    title: str | None = Field(default=None)

    @field_validator("subject")
    @classmethod
    def _strip_subject(cls, value: str) -> str:
        stripped = value.strip()
        if not stripped:
            raise ValueError("subject cannot be blank")
        return stripped

    @model_validator(mode="after")
    def _validate_cross_fields(self) -> GenerateQuizRequest:
        validate_year_range(self.year_start, self.year_end)
        normalize_education_level(self.education_level)
        distribute_difficulties(self.difficulty, 1)
        if self.provider.strip().lower() not in VALID_PROVIDERS:
            valid = ", ".join(sorted(VALID_PROVIDERS))
            raise ValueError(f"Unsupported provider '{self.provider}'. Supported values: {valid}")
        return self

    @property
    def resolved_education_level(self) -> EducationLevel:
        return normalize_education_level(self.education_level)


class QuizPackage(BaseModel):
    """Assembled, quiz-app-ready package containing validated questions and metadata."""

    model_config = ConfigDict(extra="forbid")

    quiz_id: str = Field(..., min_length=1)
    title: str = Field(..., min_length=1)
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    subject: str = Field(..., min_length=1)
    subtopic: str = Field(..., min_length=1)
    education_level: EducationLevel
    difficulty_summary: dict[str, int]
    year_range: str = Field(..., min_length=4)
    region: str = Field(default="Global")
    language: str = Field(default="en")
    total_questions: int = Field(..., ge=1)
    total_points: int = Field(..., ge=1)
    estimated_duration_minutes: int = Field(..., ge=1)
    provider_used: str = Field(..., min_length=1)
    questions: list[QuestionItem] = Field(..., min_length=1)

    @model_validator(mode="after")
    def _validate_totals(self) -> QuizPackage:
        if self.total_questions != len(self.questions):
            raise ValueError(
                f"total_questions ({self.total_questions}) must match len(questions) ({len(self.questions)})."
            )
        return self


class PDFExportRequest(BaseModel):
    """Export either an existing QuizPackage or generate one on-the-fly directly into PDF."""

    model_config = ConfigDict(extra="forbid")

    mode: PDFExportMode = Field(default=PDFExportMode.COMBINED_BOOKLET)
    quiz: QuizPackage | None = None
    generate_request: GenerateQuizRequest | None = None

    @model_validator(mode="after")
    def _require_one_source(self) -> PDFExportRequest:
        if (self.quiz is None) == (self.generate_request is None):
            raise ValueError("Provide exactly one of 'quiz' or 'generate_request', not both or neither.")
        return self
