"""QuizAssembler orchestrating hybrid generation, validation, shuffling, and QuizPackage assembly."""

from __future__ import annotations

import math
import random
import uuid
from collections import Counter
from datetime import UTC, datetime

from openquizforge.config import Settings, get_settings
from openquizforge.engine.knowledge_bank import generate_curated_question
from openquizforge.engine.llm_providers import LLMProviderEngine
from openquizforge.engine.symbolic_engine import (
    can_generate_symbolically,
    generate_symbolic_math_question,
)
from openquizforge.engine.validator import (
    QuestionValidationError,
    compute_content_hash,
    deduplicate_questions,
    validate_question_item,
)
from openquizforge.models.schemas import (
    GenerateQuizRequest,
    OptionItem,
    QuestionItem,
    QuestionType,
    QuizPackage,
)
from openquizforge.taxonomy.difficulty import distribute_difficulties
from openquizforge.taxonomy.education_levels import EDUCATION_PROFILES
from openquizforge.taxonomy.subjects import resolve_subject
from openquizforge.taxonomy.temporal import TemporalContext


def _shuffle_options(item: QuestionItem, rng: random.Random) -> QuestionItem:
    """Randomize MCQ option order deterministically while remapping correct_answer labels."""
    if item.question_type not in {QuestionType.MCQ_SINGLE, QuestionType.MCQ_MULTI} or not item.options:
        return item

    correct_labels = {
        part.strip().upper()
        for part in item.correct_answer.split(",")
        if part.strip()
    }
    tagged = [(opt, opt.label.strip().upper() in correct_labels) for opt in item.options]
    rng.shuffle(tagged)

    new_options: list[OptionItem] = []
    new_correct_labels: list[str] = []
    for idx, (opt, is_correct) in enumerate(tagged):
        new_label = chr(ord("A") + idx)
        new_options.append(
            OptionItem(
                label=new_label,
                text=opt.text,
                misconception_note=opt.misconception_note,
            )
        )
        if is_correct:
            new_correct_labels.append(new_label)

    return item.model_copy(
        update={
            "options": new_options,
            "correct_answer": ",".join(new_correct_labels),
        }
    )


class QuizAssembler:
    """Main entry point for producing verified, balanced QuizPackage objects."""

    def __init__(
        self,
        settings: Settings | None = None,
        llm_engine: LLMProviderEngine | None = None,
    ) -> None:
        self.settings = settings or get_settings()
        self.llm_engine = llm_engine or LLMProviderEngine(settings=self.settings)

    async def generate_quiz(self, request: GenerateQuizRequest) -> QuizPackage:
        """Generate, validate, shuffle, and assemble a complete QuizPackage."""
        topic = resolve_subject(request.subject, request.subtopic, request.custom_topic)
        edu_level = request.resolved_education_level
        edu_profile = EDUCATION_PROFILES[edu_level]
        difficulty_plan = distribute_difficulties(request.difficulty, request.count)
        temporal = TemporalContext.from_range(request.year_start, request.year_end)
        rng = random.Random(request.seed)

        active_provider = self.llm_engine.resolve_active_provider(request.provider)
        generated_items: list[QuestionItem] = []

        if active_provider != "offline":
            generated_items = await self.llm_engine.generate(request, difficulty_plan)
            provider_used = active_provider
        else:
            provider_used = "offline_hybrid"
            seen_hashes: set[str] = set()
            for idx, diff in enumerate(difficulty_plan):
                q_type = request.question_types[idx % len(request.question_types)]
                attempt = 0
                item: QuestionItem | None = None
                while attempt < 8:
                    variant = idx + attempt * request.count
                    if can_generate_symbolically(topic) and not topic.custom_topic:
                        candidate = generate_symbolic_math_question(
                            topic=topic,
                            education_level=edu_level,
                            difficulty=diff,
                            question_type=q_type,
                            temporal=temporal,
                            region=request.region,
                            language=request.language,
                            rng=rng,
                            variant_index=variant,
                        )
                    else:
                        candidate = generate_curated_question(
                            topic=topic,
                            education_level=edu_level,
                            difficulty=diff,
                            question_type=q_type,
                            temporal=temporal,
                            region=request.region,
                            language=request.language,
                            variant_index=variant,
                        )
                    candidate = validate_question_item(candidate)
                    if candidate.content_hash not in seen_hashes:
                        item = candidate
                        seen_hashes.add(candidate.content_hash)
                        break
                    attempt += 1

                if item is None:
                    # Guaranteed unique fallback tag when small parameter space collides
                    suffix_stem = f"{candidate.question_text} [Variant #{idx + 1}]"
                    fallback_hash = compute_content_hash(
                        suffix_stem,
                        candidate.subject,
                        candidate.subtopic,
                        candidate.education_level.value,
                        candidate.difficulty.value,
                    )
                    item = validate_question_item(
                        candidate.model_copy(
                            update={
                                "question_text": suffix_stem,
                                "content_hash": fallback_hash,
                            }
                        )
                    )
                    seen_hashes.add(item.content_hash)
                generated_items.append(item)

        # Shuffle options deterministically and run final deduplication + verification
        final_items: list[QuestionItem] = []
        for q in deduplicate_questions(generated_items):
            shuffled = _shuffle_options(q, rng)
            final_items.append(validate_question_item(shuffled))

        if not final_items:
            raise QuestionValidationError("No valid questions remained after generation and validation.")

        diff_counts = dict(Counter(q.difficulty.value for q in final_items))
        total_points = sum(q.points for q in final_items)
        total_seconds = sum(q.estimated_time_seconds for q in final_items)
        est_minutes = max(1, math.ceil(total_seconds / 60))

        quiz_title = request.title or (
            f"{topic.display_name} ({topic.subtopic}) — {edu_profile.label} Assessment"
        )
        return QuizPackage(
            quiz_id=str(uuid.uuid4()),
            title=quiz_title,
            created_at=datetime.now(UTC),
            subject=topic.display_name,
            subtopic=topic.subtopic,
            education_level=edu_level,
            difficulty_summary=diff_counts,
            year_range=temporal.label,
            region=request.region,
            language=request.language,
            total_questions=len(final_items),
            total_points=total_points,
            estimated_duration_minutes=est_minutes,
            provider_used=provider_used,
            questions=final_items,
        )
