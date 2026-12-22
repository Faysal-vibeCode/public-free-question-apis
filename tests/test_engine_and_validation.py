"""TDD tests for OpenQuizForge hybrid engine (SymPy symbolic, curated bank, LLM providers, validator, assembler)."""

from __future__ import annotations

import json

import httpx
import pytest

from openquizforge.config import Settings
from openquizforge.engine.assembler import QuizAssembler
from openquizforge.engine.llm_providers import LLMProviderEngine
from openquizforge.engine.prompt_builder import build_generation_prompt
from openquizforge.engine.validator import QuestionValidationError, validate_question_item
from openquizforge.models.schemas import (
    EpistemicStatus,
    GenerateQuizRequest,
    OptionItem,
    QuestionItem,
    QuestionType,
    TimePeriodMeta,
)
from openquizforge.taxonomy.difficulty import DifficultyLevel
from openquizforge.taxonomy.education_levels import EducationLevel
from openquizforge.taxonomy.subjects import ALL_SUBJECTS


@pytest.mark.asyncio
async def test_math_symbolic_generation_across_levels_and_all_four_difficulties():
    assembler = QuizAssembler()

    # Nursery arithmetic
    nursery_req = GenerateQuizRequest(
        subject="Mathematics",
        subtopic="Arithmetic",
        education_level="nursery",
        difficulty="entry",
        count=4,
        seed=10,
    )
    nursery_quiz = await assembler.generate_quiz(nursery_req)
    assert nursery_quiz.total_questions == 4
    assert all(q.education_level == EducationLevel.NURSERY for q in nursery_quiz.questions)
    assert all(q.difficulty == DifficultyLevel.ENTRY for q in nursery_quiz.questions)
    for q in nursery_quiz.questions:
        assert len(q.options) == 4
        matched = [o for o in q.options if o.label == q.correct_answer]
        assert len(matched) == 1
        assert matched[0].text == q.canonical_answer_text

    # A-Level Calculus across all 4 tiers
    alevel_req = GenerateQuizRequest(
        subject="Mathematics",
        subtopic="Calculus",
        education_level="a_level",
        difficulty="all_four",
        count=8,
        seed=42,
    )
    alevel_quiz = await assembler.generate_quiz(alevel_req)
    assert alevel_quiz.total_questions == 8
    assert alevel_quiz.difficulty_summary == {
        "entry": 2,
        "intermediate": 2,
        "advanced": 2,
        "expert": 2,
    }
    hashes = {q.content_hash for q in alevel_quiz.questions}
    assert len(hashes) == 8

    # PhD Statistics at expert level
    phd_req = GenerateQuizRequest(
        subject="Mathematics",
        subtopic="Statistics",
        education_level="phd",
        difficulty="expert",
        count=4,
        seed=99,
    )
    phd_quiz = await assembler.generate_quiz(phd_req)
    assert phd_quiz.total_questions == 4
    assert all(q.difficulty == DifficultyLevel.EXPERT for q in phd_quiz.questions)
    assert all(q.education_level == EducationLevel.PHD for q in phd_quiz.questions)


@pytest.mark.asyncio
async def test_all_35_subjects_and_custom_world_topics_generate_cleanly():
    assembler = QuizAssembler()

    for subj in ALL_SUBJECTS:
        req = GenerateQuizRequest(
            subject=subj.name,
            subtopic=subj.subtopics[0],
            education_level="o_level",
            difficulty="all_four",
            count=4,
            year_start=1701,
            year_end=2027,
            seed=7,
        )
        pkg = await assembler.generate_quiz(req)
        assert pkg.total_questions == 4
        assert len({q.difficulty for q in pkg.questions}) == 4
        assert len({q.content_hash for q in pkg.questions}) == 4

    # Custom world topic
    custom_req = GenerateQuizRequest(
        subject="Tea Cultivation in Sylhet",
        education_level="mba",
        difficulty="all_four",
        count=4,
        region="Bangladesh",
        year_start=1850,
        year_end=2027,
        seed=15,
    )
    custom_pkg = await assembler.generate_quiz(custom_req)
    assert custom_pkg.total_questions == 4
    assert custom_pkg.subject == "Tea Cultivation in Sylhet"
    assert custom_pkg.region == "Bangladesh"


@pytest.mark.asyncio
async def test_temporal_grounding_18th_century_and_2027_epistemic_tags():
    assembler = QuizAssembler()

    hist_req = GenerateQuizRequest(
        subject="History / Social Studies",
        subtopic="World History",
        education_level="university",
        difficulty="advanced",
        count=4,
        year_start=1701,
        year_end=1800,
        seed=5,
    )
    hist_pkg = await assembler.generate_quiz(hist_req)
    for q in hist_pkg.questions:
        assert 1701 <= q.time_period.focus_year <= 1800
        assert q.time_period.epistemic_status == EpistemicStatus.HISTORICAL_VERIFIED

    astro_2027_req = GenerateQuizRequest(
        subject="Astronomy",
        subtopic="Space Science",
        education_level="university",
        difficulty="all_four",
        count=4,
        year_start=2027,
        year_end=2027,
        seed=12,
    )
    astro_pkg = await assembler.generate_quiz(astro_2027_req)
    for q in astro_pkg.questions:
        assert q.time_period.focus_year == 2027
        assert q.time_period.epistemic_status in {
            EpistemicStatus.SCHEDULED_2027,
            EpistemicStatus.ANALYTICAL_PROJECTION_2027,
        }


@pytest.mark.asyncio
async def test_all_question_types_and_reproducible_seed_shuffling():
    assembler = QuizAssembler()
    req = GenerateQuizRequest(
        subject="Computer Science / IT",
        subtopic="Programming",
        education_level="university",
        difficulty="all_four",
        question_types=[
            QuestionType.MCQ_SINGLE,
            QuestionType.MCQ_MULTI,
            QuestionType.TRUE_FALSE,
            QuestionType.FILL_IN_BLANK,
            QuestionType.SHORT_ANSWER,
            QuestionType.WORKED_CALCULATION,
            QuestionType.CASE_STUDY,
        ],
        count=14,
        seed=42,
    )
    pkg1 = await assembler.generate_quiz(req)
    pkg2 = await assembler.generate_quiz(req)

    assert pkg1.total_questions == 14
    assert len({q.content_hash for q in pkg1.questions}) == 14
    assert {q.question_type for q in pkg1.questions} == set(req.question_types)
    assert [q.correct_answer for q in pkg1.questions] == [q.correct_answer for q in pkg2.questions]


def test_validator_catches_bad_answers_duplicate_options_and_2027_epistemic_errors():
    base_item = QuestionItem(
        id="bad-1",
        content_hash="hash0001",
        subject="Science",
        subtopic="Physics",
        education_level=EducationLevel.O_LEVEL,
        difficulty=DifficultyLevel.INTERMEDIATE,
        bloom_level="Apply",
        question_type=QuestionType.MCQ_SINGLE,
        region="Global",
        language="en",
        time_period=TimePeriodMeta(
            year_or_range="2027",
            focus_year=2027,
            epistemic_status=EpistemicStatus.HISTORICAL_VERIFIED,  # Invalid for 2027!
        ),
        question_text="What happens to gravitational potential energy as height doubles?",
        options=[
            OptionItem(label="A", text="It doubles"),
            OptionItem(label="B", text="It halves"),
            OptionItem(label="C", text="It stays zero"),
            OptionItem(label="D", text="It quadruples"),
        ],
        correct_answer="A",
        canonical_answer_text="It doubles",
        explanation="U = mgh, so doubling h doubles U.",
        points=2,
        estimated_time_seconds=60,
        tags=["physics"],
    )
    with pytest.raises(QuestionValidationError, match="epistemic_status"):
        validate_question_item(base_item)

    dup_opts = base_item.model_copy(
        update={
            "time_period": TimePeriodMeta(
                year_or_range="2027",
                focus_year=2027,
                epistemic_status=EpistemicStatus.ANALYTICAL_PROJECTION_2027,
            ),
            "options": [
                OptionItem(label="A", text="It doubles"),
                OptionItem(label="B", text="it doubles"),
                OptionItem(label="C", text="It stays zero"),
                OptionItem(label="D", text="It quadruples"),
            ],
        }
    )
    with pytest.raises(QuestionValidationError, match="duplicate"):
        validate_question_item(dup_opts)

    wrong_label = dup_opts.model_copy(
        update={
            "options": base_item.options,
            "correct_answer": "Z",
        }
    )
    with pytest.raises(QuestionValidationError, match="correct_answer"):
        validate_question_item(wrong_label)


@pytest.mark.asyncio
async def test_prompt_builder_and_llm_provider_adapters_with_mock_http():
    req = GenerateQuizRequest(
        subject="Foreign Languages",
        subtopic="Chinese",
        education_level="a_level",
        difficulty="all_four",
        count=1,
        year_start=1701,
        year_end=2027,
        region="East Asia",
        language="en",
        provider="openai",
    )
    prompt = build_generation_prompt(req, [DifficultyLevel.ADVANCED])
    assert "Foreign Languages" in prompt
    assert "Chinese" in prompt
    assert "1701" in prompt and "2027" in prompt
    assert "A-Level" in prompt

    sample_llm_payload = {
        "questions": [
            {
                "question_text": "In Mandarin Chinese, which tone is a high level tone in standard Pinyin?",
                "question_type": "mcq_single",
                "difficulty": "advanced",
                "focus_year": 1958,
                "epistemic_status": "historical_verified",
                "options": [
                    {"label": "A", "text": "First tone (ā)", "misconception_note": None},
                    {"label": "B", "text": "Second tone (á)", "misconception_note": "Rising tone"},
                    {"label": "C", "text": "Third tone (ǎ)", "misconception_note": "Dipping tone"},
                    {"label": "D", "text": "Fourth tone (à)", "misconception_note": "Falling tone"},
                ],
                "correct_answer": "A",
                "canonical_answer_text": "First tone (ā)",
                "explanation": "Hanyu Pinyin (adopted in 1958) marks the high-level first tone with a macron (ā).",
                "tags": ["chinese", "pinyin", "tones"],
            }
        ]
    }

    def openai_handler(request: httpx.Request) -> httpx.Response:
        assert request.url.path.endswith("/chat/completions")
        return httpx.Response(
            200,
            json={"choices": [{"message": {"content": json.dumps(sample_llm_payload)}}]},
        )

    def anthropic_handler(request: httpx.Request) -> httpx.Response:
        assert request.url.path.endswith("/v1/messages")
        return httpx.Response(
            200,
            json={"content": [{"type": "text", "text": json.dumps(sample_llm_payload)}]},
        )

    def gemini_handler(request: httpx.Request) -> httpx.Response:
        assert "generateContent" in request.url.path
        assert request.headers.get("x-goog-api-key") == "test-gemini"
        assert "key=" not in str(request.url)
        return httpx.Response(
            200,
            json={
                "candidates": [
                    {"content": {"parts": [{"text": json.dumps(sample_llm_payload)}]}}
                ]
            },
        )

    settings = Settings(
        openai_api_key="test-openai",
        anthropic_api_key="test-anthropic",
        gemini_api_key="test-gemini",
    )

    for provider_name, handler in [
        ("openai", openai_handler),
        ("anthropic", anthropic_handler),
        ("gemini", gemini_handler),
    ]:
        client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
        engine = LLMProviderEngine(settings=settings, http_client=client)
        items = await engine.generate(
            req.model_copy(update={"provider": provider_name}),
            [DifficultyLevel.ADVANCED],
        )
        await client.aclose()
        assert len(items) == 1
        assert items[0].correct_answer == "A"
        assert items[0].canonical_answer_text == "First tone (ā)"
