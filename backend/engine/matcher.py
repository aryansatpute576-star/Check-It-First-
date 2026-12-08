"""Cross-document name normalization and RapidFuzz matching engine."""

from __future__ import annotations

import re
from dataclasses import dataclass

from rapidfuzz import fuzz

HONORIFIC_PATTERN = re.compile(
    r"\b(?:MR|MRS|MS|MISS|KUM|KUMARI|KU|SHRI|SHRIMATI|SMT|DR|PROF)\b\.?",
    re.IGNORECASE,
)
PUNCTUATION_PATTERN = re.compile(r"[^\w\s]")

TOKEN_SORT_PASS_THRESHOLD = 92.0
TOKEN_SET_CRITICAL_THRESHOLD = 80.0


@dataclass(frozen=True)
class NameMatchResult:
    status: str  # "PASSED" | "WARNING" | "CRITICAL"
    code: str | None
    sort_score: float
    set_score: float
    normalized_anchor: str
    normalized_target: str


def normalize_name(name: str | None) -> str:
    """Strip honorifics, punctuation, and extra whitespace for name comparison."""
    if not name:
        return ""
    cleaned = HONORIFIC_PATTERN.sub(" ", name)
    cleaned = PUNCTUATION_PATTERN.sub(" ", cleaned)
    cleaned = re.sub(r"\s+", " ", cleaned).strip().lower()
    return cleaned


def _has_conflicting_tokens(tokens_a: list[str], tokens_b: list[str]) -> bool:
    """Detect distinct non-initial name tokens on both sides (e.g. parent vs student)."""
    set_a = set(tokens_a)
    set_b = set(tokens_b)
    diff_a = [t for t in set_a - set_b]
    diff_b = [t for t in set_b - set_a]

    if diff_a and diff_b:
        # Allow single-character initials if they match the first letter of an unmatched token
        unmatched_a = [
            t for t in diff_a if not (len(t) == 1 and any(b.startswith(t) for b in diff_b))
        ]
        unmatched_b = [
            t for t in diff_b if not (len(t) == 1 and any(a.startswith(t) for a in diff_a))
        ]
        if unmatched_a and unmatched_b:
            return True

    # Detect parent's 2-token name (Father + Surname) vs student's 3-token name (First + Father + Surname)
    if len(tokens_a) >= 3 and len(tokens_b) == 2:
        if tokens_a[0] not in set_b and tokens_a[1] in set_b and tokens_a[-1] in set_b:
            return True
    if len(tokens_b) >= 3 and len(tokens_a) == 2:
        if tokens_b[0] not in set_a and tokens_b[1] in set_a and tokens_b[-1] in set_a:
            return True

    return False


def compare_names(anchor_name: str, target_name: str) -> NameMatchResult:
    """Compare two names handling surname-first swaps, middle-name omissions, and mismatches."""
    norm_a = normalize_name(anchor_name)
    norm_b = normalize_name(target_name)

    if not norm_a or not norm_b:
        return NameMatchResult(
            status="WARNING",
            code="NAME_MISSING_FOR_COMPARISON",
            sort_score=0.0,
            set_score=0.0,
            normalized_anchor=norm_a,
            normalized_target=norm_b,
        )

    sort_score = round(float(fuzz.token_sort_ratio(norm_a, norm_b)), 1)
    set_score = round(float(fuzz.token_set_ratio(norm_a, norm_b)), 1)

    if sort_score >= TOKEN_SORT_PASS_THRESHOLD:
        return NameMatchResult(
            status="PASSED",
            code=None,
            sort_score=sort_score,
            set_score=set_score,
            normalized_anchor=norm_a,
            normalized_target=norm_b,
        )

    tokens_a = norm_a.split()
    tokens_b = norm_b.split()

    if set_score < TOKEN_SET_CRITICAL_THRESHOLD or _has_conflicting_tokens(tokens_a, tokens_b):
        return NameMatchResult(
            status="CRITICAL",
            code="NAME_CRITICAL_MISMATCH",
            sort_score=sort_score,
            set_score=set_score,
            normalized_anchor=norm_a,
            normalized_target=norm_b,
        )

    return NameMatchResult(
        status="WARNING",
        code="NAME_PARTIAL_MISMATCH",
        sort_score=sort_score,
        set_score=set_score,
        normalized_anchor=norm_a,
        normalized_target=norm_b,
    )
