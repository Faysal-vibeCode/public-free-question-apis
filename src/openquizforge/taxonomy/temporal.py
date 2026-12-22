"""Temporal span validation (18th century / 1700 through 2027) and epistemic tagging."""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum

MIN_SUPPORTED_YEAR = 1700
DEFAULT_START_YEAR = 1701
MAX_SUPPORTED_YEAR = 2027


class EpistemicStatus(StrEnum):
    """Epistemic truthfulness classification across historical, current, and 2027 horizons."""

    HISTORICAL_VERIFIED = "historical_verified"
    CONTEMPORARY_VERIFIED = "contemporary_verified"
    SCHEDULED_2027 = "scheduled_2027"
    ANALYTICAL_PROJECTION_2027 = "analytical_projection_2027"


@dataclass(frozen=True)
class TemporalContext:
    """Validated temporal window for question generation."""

    year_start: int
    year_end: int
    label: str
    era_description: str

    @classmethod
    def from_range(cls, year_start: int, year_end: int) -> TemporalContext:
        start, end = validate_year_range(year_start, year_end)
        label = f"{start}" if start == end else f"{start}-{end}"
        return cls(
            year_start=start,
            year_end=end,
            label=label,
            era_description=describe_era_span(start, end),
        )


def validate_year_range(year_start: int, year_end: int) -> tuple[int, int]:
    """Validate that temporal bounds lie within 1700..2027 and year_start <= year_end."""
    if year_start < MIN_SUPPORTED_YEAR:
        raise ValueError(
            f"year_start ({year_start}) must be >= {MIN_SUPPORTED_YEAR} (18th century scope)."
        )
    if year_end > MAX_SUPPORTED_YEAR:
        raise ValueError(
            f"year_end ({year_end}) must be <= {MAX_SUPPORTED_YEAR}."
        )
    if year_start > year_end:
        raise ValueError(
            f"year_start ({year_start}) cannot be greater than year_end ({year_end})."
        )
    return year_start, year_end


def classify_epistemic_status(
    focus_year: int,
    *,
    is_scheduled_event: bool = False,
) -> EpistemicStatus:
    """Classify the epistemic status of an item anchored to a specific year."""
    if focus_year < MIN_SUPPORTED_YEAR:
        raise ValueError(f"focus_year ({focus_year}) is below supported minimum {MIN_SUPPORTED_YEAR}.")
    if focus_year <= 2024:
        return EpistemicStatus.HISTORICAL_VERIFIED
    if focus_year <= 2026:
        return EpistemicStatus.CONTEMPORARY_VERIFIED
    if focus_year == 2027:
        return (
            EpistemicStatus.SCHEDULED_2027
            if is_scheduled_event
            else EpistemicStatus.ANALYTICAL_PROJECTION_2027
        )
    raise ValueError(f"focus_year ({focus_year}) exceeds supported maximum {MAX_SUPPORTED_YEAR}.")


def describe_era_span(year_start: int, year_end: int) -> str:
    """Return a concise pedagogical era label for a year range."""
    eras: list[str] = []
    if year_start <= 1800 and year_end >= 1700:
        eras.append("18th Century (Enlightenment & Early Industrial Era)")
    if year_start <= 1900 and year_end >= 1801:
        eras.append("19th Century (Industrialization & Scientific Modernization)")
    if year_start <= 2000 and year_end >= 1901:
        eras.append("20th Century (Modern Science, Geopolitics & Digital Foundations)")
    if year_start <= 2026 and year_end >= 2001:
        eras.append("21st Century Contemporary Era (2001-2026)")
    if year_end >= 2027:
        eras.append("2027 Horizon (Scheduled Milestones & Analytical Scenarios)")
    return "; ".join(eras) if eras else f"{year_start}-{year_end}"
