"""
Robust JSON extraction from LLM output.

LLMs frequently wrap JSON in markdown code fences or include preamble text.
This module provides two helpers:

  extract_json        — strip fences, attempt json.loads, fall back to regex
                        block extraction; raise JSONParseError on total failure.
  build_partial_analysis — build a minimal valid AIAnalysisExtraction when
                           extraction fails, flagged for human review.
"""
from __future__ import annotations

import json
import re

from app.core.exceptions import JSONParseError
from app.schemas.ai_analysis import AIAnalysisExtraction


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def extract_json(raw: str) -> dict:
    """
    Parse a JSON object from an LLM response string.

    Strategy
    --------
    1. Strip markdown code fences (```json ... ``` or ``` ... ```).
    2. Attempt ``json.loads`` on the cleaned string.
    3. If that fails, use a greedy ``{...}`` regex to pull the first JSON
       object from the raw string and attempt ``json.loads`` on that block.
    4. Raise ``JSONParseError`` if all attempts fail.

    Parameters
    ----------
    raw:
        The raw string returned by the LLM.

    Returns
    -------
    dict
        The parsed JSON object.

    Raises
    ------
    JSONParseError
        When no valid JSON object can be extracted.
    """
    # Step 1 — strip markdown code fences
    # Handles ```json ... ```, ``` ... ```, and leading/trailing whitespace.
    fence_pattern = re.compile(r"```(?:json)?\s*(.*?)\s*```", re.DOTALL)
    fence_match = fence_pattern.search(raw)
    cleaned = fence_match.group(1) if fence_match else raw.strip()

    # Step 2 — direct parse on cleaned text
    try:
        result = json.loads(cleaned)
        if isinstance(result, dict):
            return result
    except (json.JSONDecodeError, ValueError):
        pass

    # Step 3 — regex extraction of first {...} block from the original raw string
    block_match = re.search(r"\{.*\}", raw, re.DOTALL)
    if block_match:
        try:
            result = json.loads(block_match.group())
            if isinstance(result, dict):
                return result
        except (json.JSONDecodeError, ValueError):
            pass

    raise JSONParseError(
        "Failed to extract valid JSON from LLM response",
        detail=f"Raw response (first 200 chars): {raw[:200]}",
    )


def build_partial_analysis(raw: str, error: Exception) -> AIAnalysisExtraction:
    """
    Construct a minimal valid ``AIAnalysisExtraction`` when JSON parsing fails.

    The returned object has ``needs_human_review=True`` and captures both the
    parse error message and the raw LLM output (truncated to 500 chars) in
    ``uncertainties`` so an operator can inspect and correct the record.

    Parameters
    ----------
    raw:
        The raw LLM response string that could not be parsed.
    error:
        The exception that caused the parsing failure.

    Returns
    -------
    AIAnalysisExtraction
        A partial analysis object flagged for human review.
    """
    return AIAnalysisExtraction(
        incident_type="other_unknown",
        summary="AI analysis failed — manual review required",
        priority_suggestion="uncertain_incomplete",
        needs_human_review=True,
        uncertainties=[
            f"JSON parse error: {str(error)}",
            f"Raw AI response: {raw[:500]}",
        ],
        missing_information=["all fields — AI extraction failed"],
        location_text=None,
        caller_name=None,
        caller_phone=None,
        people_involved=None,
        injuries_reported=None,
    )
