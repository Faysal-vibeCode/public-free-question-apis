"""Provider-agnostic async LLM adapter supporting OpenAI, Ollama, Anthropic, and Gemini."""

from __future__ import annotations

import json
import re
import uuid
from typing import Any

import httpx

from openquizforge.config import Settings, get_settings
from openquizforge.engine.prompt_builder import build_generation_prompt
from openquizforge.engine.validator import (
    QuestionValidationError,
    compute_content_hash,
    validate_question_item,
)
from openquizforge.models.schemas import (
    EpistemicStatus,
    GenerateQuizRequest,
    OptionItem,
    QuestionItem,
    QuestionType,
    TimePeriodMeta,
)
from openquizforge.taxonomy.difficulty import (
    DIFFICULTY_PROFILES,
    DifficultyLevel,
    normalize_difficulty,
)
from openquizforge.taxonomy.education_levels import EDUCATION_PROFILES
from openquizforge.taxonomy.subjects import resolve_subject
from openquizforge.taxonomy.temporal import TemporalContext, classify_epistemic_status


def _extract_json_object(raw_text: str) -> dict[str, Any]:
    """Parse a JSON object from LLM text, handling optional code fences or surrounding prose."""
    cleaned = raw_text.strip()
    try:
        parsed = json.loads(cleaned)
        if isinstance(parsed, dict):
            return parsed
    except json.JSONDecodeError:
        pass

    for match in re.finditer(r"```(?:json)?\s*(\{.*?\})\s*```", cleaned, flags=re.DOTALL):
        try:
            parsed = json.loads(match.group(1))
            if isinstance(parsed, dict):
                return parsed
        except json.JSONDecodeError:
            continue

    start = cleaned.find("{")
    end = cleaned.rfind("}")
    if start != -1 and end > start:
        parsed = json.loads(cleaned[start : end + 1])
        if isinstance(parsed, dict):
            return parsed

    raise ValueError("LLM response did not contain a valid JSON object with 'questions'.")


class LLMProviderEngine:
    """Async multi-provider LLM client producing validated QuestionItem lists."""

    def __init__(
        self,
        settings: Settings | None = None,
        http_client: httpx.AsyncClient | None = None,
    ) -> None:
        self.settings = settings or get_settings()
        self._external_client = http_client

    def resolve_active_provider(self, requested: str) -> str:
        """Resolve 'auto' to the highest-priority configured provider or 'offline'."""
        choice = requested.strip().lower()
        if choice == "auto":
            if self.settings.default_provider and self.settings.default_provider != "auto":
                choice = self.settings.default_provider.lower()
            elif self.settings.openai_api_key and self.settings.openai_api_key.get_secret_value():
                return "openai"
            elif self.settings.anthropic_api_key and self.settings.anthropic_api_key.get_secret_value():
                return "anthropic"
            elif self.settings.gemini_api_key and self.settings.gemini_api_key.get_secret_value():
                return "gemini"
            elif self.settings.ollama_base_url:
                return "ollama"
            else:
                return "offline"
        return choice

    async def generate(
        self,
        request: GenerateQuizRequest,
        difficulty_plan: list[DifficultyLevel],
    ) -> list[QuestionItem]:
        """Call the selected external/local LLM provider and validate returned QuestionItems."""
        provider = self.resolve_active_provider(request.provider)
        prompt = build_generation_prompt(request, difficulty_plan)

        if self._external_client is not None:
            raw_text = await self._dispatch(self._external_client, provider, prompt)
        else:
            async with httpx.AsyncClient(timeout=60.0) as client:
                raw_text = await self._dispatch(client, provider, prompt)

        payload = _extract_json_object(raw_text)
        raw_items = payload.get("questions")
        if not isinstance(raw_items, list) or not raw_items:
            raise QuestionValidationError(f"Provider '{provider}' returned no questions.")

        return self._convert_items(request, difficulty_plan, raw_items)

    async def _dispatch(self, client: httpx.AsyncClient, provider: str, prompt: str) -> str:
        if provider == "openai":
            if not self.settings.openai_api_key or not self.settings.openai_api_key.get_secret_value():
                raise ValueError("OPENQUIZ_OPENAI_API_KEY is not configured.")
            api_key = self.settings.openai_api_key.get_secret_value()
            base = self.settings.openai_base_url.rstrip("/")
            resp = await client.post(
                f"{base}/chat/completions",
                headers={"Authorization": f"Bearer {api_key}"},
                json={
                    "model": self.settings.openai_model,
                    "response_format": {"type": "json_object"},
                    "messages": [
                        {"role": "system", "content": "Return strict valid JSON only."},
                        {"role": "user", "content": prompt},
                    ],
                },
            )
            resp.raise_for_status()
            data = resp.json()
            choices = data.get("choices") or []
            if not choices or not isinstance(choices[0], dict):
                raise ValueError("OpenAI response contained no choices.")
            content = (choices[0].get("message") or {}).get("content")
            if not isinstance(content, str):
                raise ValueError("OpenAI choice message contained no text content.")
            return content

        if provider == "ollama":
            if not self.settings.ollama_base_url:
                raise ValueError("OPENQUIZ_OLLAMA_BASE_URL is not configured.")
            base = self.settings.ollama_base_url.rstrip("/")
            resp = await client.post(
                f"{base}/chat/completions",
                json={
                    "model": self.settings.ollama_model,
                    "response_format": {"type": "json_object"},
                    "messages": [
                        {"role": "system", "content": "Return strict valid JSON only."},
                        {"role": "user", "content": prompt},
                    ],
                },
            )
            resp.raise_for_status()
            data = resp.json()
            choices = data.get("choices") or []
            if not choices or not isinstance(choices[0], dict):
                raise ValueError("Ollama response contained no choices.")
            content = (choices[0].get("message") or {}).get("content")
            if not isinstance(content, str):
                raise ValueError("Ollama choice message contained no text content.")
            return content

        if provider == "anthropic":
            if not self.settings.anthropic_api_key or not self.settings.anthropic_api_key.get_secret_value():
                raise ValueError("OPENQUIZ_ANTHROPIC_API_KEY is not configured.")
            api_key = self.settings.anthropic_api_key.get_secret_value()
            resp = await client.post(
                "https://api.anthropic.com/v1/messages",
                headers={
                    "x-api-key": api_key,
                    "anthropic-version": "2023-06-01",
                },
                json={
                    "model": self.settings.anthropic_model,
                    "max_tokens": 4096,
                    "messages": [{"role": "user", "content": prompt}],
                },
            )
            resp.raise_for_status()
            data = resp.json()
            blocks = data.get("content") or []
            for block in blocks:
                if isinstance(block, dict) and block.get("type") == "text" and isinstance(block.get("text"), str):
                    return block["text"]
            raise ValueError("Anthropic response contained no text block.")

        if provider == "gemini":
            if not self.settings.gemini_api_key or not self.settings.gemini_api_key.get_secret_value():
                raise ValueError("OPENQUIZ_GEMINI_API_KEY is not configured.")
            api_key = self.settings.gemini_api_key.get_secret_value()
            url = (
                f"https://generativelanguage.googleapis.com/v1beta/models/"
                f"{self.settings.gemini_model}:generateContent"
            )
            resp = await client.post(
                url,
                headers={"x-goog-api-key": api_key},
                json={
                    "contents": [{"parts": [{"text": prompt}]}],
                    "generationConfig": {"responseMimeType": "application/json"},
                },
            )
            resp.raise_for_status()
            data = resp.json()
            candidates = data.get("candidates") or []
            if not candidates or not isinstance(candidates[0], dict):
                raise ValueError("Gemini response contained no candidates (possibly safety-filtered).")
            parts = ((candidates[0].get("content") or {}).get("parts")) or []
            for part in parts:
                if isinstance(part, dict) and isinstance(part.get("text"), str):
                    return part["text"]
            raise ValueError("Gemini response candidate contained no text part.")

        raise ValueError(f"Unsupported LLM provider '{provider}'.")

    def _convert_items(
        self,
        request: GenerateQuizRequest,
        difficulty_plan: list[DifficultyLevel],
        raw_items: list[dict[str, Any]],
    ) -> list[QuestionItem]:
        topic = resolve_subject(request.subject, request.subtopic, request.custom_topic)
        edu_level = request.resolved_education_level
        edu_profile = EDUCATION_PROFILES[edu_level]
        temporal = TemporalContext.from_range(request.year_start, request.year_end)

        results: list[QuestionItem] = []
        for idx, raw in enumerate(raw_items):
            if not isinstance(raw, dict):
                raise QuestionValidationError(f"Question item #{idx + 1} must be a JSON object.")

            for required_key in ("question_text", "correct_answer", "explanation"):
                if not raw.get(required_key):
                    raise QuestionValidationError(
                        f"Question item #{idx + 1} missing required field '{required_key}'."
                    )

            diff = normalize_difficulty(
                raw.get("difficulty") or difficulty_plan[idx % len(difficulty_plan)].value
            )
            diff_profile = DIFFICULTY_PROFILES[diff]

            raw_qtype = raw.get("question_type") or request.question_types[0].value
            q_type = QuestionType(raw_qtype)

            raw_year = raw.get("focus_year")
            focus_year = int(raw_year) if raw_year is not None else temporal.year_end
            focus_year = max(temporal.year_start, min(temporal.year_end, focus_year))

            raw_epistemic = raw.get("epistemic_status")
            if raw_epistemic and raw_epistemic in {e.value for e in EpistemicStatus}:
                epistemic = EpistemicStatus(raw_epistemic)
                if focus_year <= 2024:
                    epistemic = EpistemicStatus.HISTORICAL_VERIFIED
                elif focus_year in (2025, 2026):
                    epistemic = EpistemicStatus.CONTEMPORARY_VERIFIED
                elif focus_year == 2027 and epistemic not in {
                    EpistemicStatus.SCHEDULED_2027,
                    EpistemicStatus.ANALYTICAL_PROJECTION_2027,
                }:
                    epistemic = EpistemicStatus.ANALYTICAL_PROJECTION_2027
            else:
                epistemic = classify_epistemic_status(focus_year)

            raw_options = raw.get("options") or []
            options = [
                OptionItem(
                    label=str(o["label"]).strip().upper(),
                    text=str(o["text"]).strip(),
                    misconception_note=o.get("misconception_note"),
                )
                for o in raw_options
                if isinstance(o, dict) and o.get("label") and o.get("text")
            ]

            q_text = str(raw["question_text"]).strip()
            c_hash = compute_content_hash(
                q_text,
                topic.display_name,
                topic.subtopic,
                edu_level.value,
                diff.value,
            )
            raw_tags = raw.get("tags") or [topic.slug, diff.value]
            item = QuestionItem(
                id=str(uuid.uuid4()),
                content_hash=c_hash,
                subject=topic.display_name,
                subtopic=topic.subtopic,
                education_level=edu_level,
                difficulty=diff,
                bloom_level=diff_profile.bloom_level,
                question_type=q_type,
                region=request.region,
                language=request.language,
                time_period=TimePeriodMeta(
                    year_or_range=temporal.label,
                    focus_year=focus_year,
                    epistemic_status=epistemic,
                ),
                question_text=q_text,
                options=options,
                correct_answer=str(raw["correct_answer"]).strip(),
                canonical_answer_text=str(
                    raw.get("canonical_answer_text") or raw["correct_answer"]
                ).strip(),
                explanation=str(raw["explanation"]).strip(),
                points=max(1, round(edu_profile.base_points * diff_profile.point_multiplier)),
                estimated_time_seconds=max(
                    15, round(edu_profile.base_time_seconds * diff_profile.time_multiplier)
                ),
                tags=[str(t) for t in raw_tags],
            )
            results.append(validate_question_item(item))
        return results
