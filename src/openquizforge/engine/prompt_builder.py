"""Pedagogical and temporal prompt compiler for external cloud and local LLM providers."""

from __future__ import annotations

from openquizforge.models.schemas import GenerateQuizRequest
from openquizforge.taxonomy.difficulty import DIFFICULTY_PROFILES, DifficultyLevel
from openquizforge.taxonomy.education_levels import EDUCATION_PROFILES
from openquizforge.taxonomy.subjects import resolve_subject
from openquizforge.taxonomy.temporal import TemporalContext


def build_generation_prompt(
    request: GenerateQuizRequest,
    difficulty_plan: list[DifficultyLevel],
) -> str:
    """Compile a strict structured-output generation prompt calibrated across all 5 axes."""
    topic = resolve_subject(request.subject, request.subtopic, request.custom_topic)
    edu = EDUCATION_PROFILES[request.resolved_education_level]
    temporal = TemporalContext.from_range(request.year_start, request.year_end)
    q_types = ", ".join(qt.value for qt in request.question_types)
    diff_sequence = ", ".join(d.value for d in difficulty_plan)
    diff_rubrics = "\n".join(
        f"- {d.value} ({DIFFICULTY_PROFILES[d].label}): Bloom='{DIFFICULTY_PROFILES[d].bloom_level}'; "
        f"{DIFFICULTY_PROFILES[d].cognitive_focus}"
        for d in sorted(set(difficulty_plan), key=lambda x: list(DifficultyLevel).index(x))
    )

    return f"""You are OpenQuizForge, a rigorous global psychometrician and curriculum author.
Generate exactly {len(difficulty_plan)} unique, factually accurate questions as a strict JSON object: {{"questions": [...]}}.

TARGET SPECIFICATION:
- Subject: {topic.display_name}
- Subtopic: {topic.subtopic}
- Custom Focus: {topic.custom_topic or "None"}
- Educational Level: {edu.label} ({edu.age_or_stage})
  - Vocabulary & Tone: {edu.vocabulary_guidance}
  - Preferred Command Verbs: {", ".join(edu.command_verbs)}
- Difficulty Sequence (exact order): [{diff_sequence}]
{diff_rubrics}
- Question Types Allowed: {q_types}
- Temporal Range: {temporal.year_start} to {temporal.year_end} ({temporal.era_description})
  - Epistemic Rules:
    * focus_year <= 2024 -> epistemic_status MUST be "historical_verified"
    * focus_year in [2025, 2026] -> epistemic_status MUST be "contemporary_verified"
    * focus_year == 2027 -> epistemic_status MUST be "scheduled_2027" (confirmed calendar/astronomical/institutional event) OR "analytical_projection_2027" (explicit forward scenario)
- Region / Cultural Context: {request.region}
- Output Language (ISO): {request.language}

REQUIRED JSON SCHEMA PER QUESTION:
{{
  "question_text": "Unambiguous stem",
  "question_type": "mcq_single | mcq_multi | true_false | fill_in_blank | short_answer | worked_calculation | case_study",
  "difficulty": "entry | intermediate | advanced | expert",
  "focus_year": {temporal.year_start}..{temporal.year_end},
  "epistemic_status": "historical_verified | contemporary_verified | scheduled_2027 | analytical_projection_2027",
  "options": [{{"label": "A", "text": "...", "misconception_note": null}}],
  "correct_answer": "A (or A,B for mcq_multi, or exact answer text for open-ended)",
  "canonical_answer_text": "Exact answer string",
  "explanation": "Complete worked explanation or grading rubric",
  "tags": ["tag1", "tag2"]
}}
Return ONLY valid JSON with no markdown commentary outside the JSON object."""
