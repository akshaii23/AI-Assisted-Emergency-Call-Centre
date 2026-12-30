"""
Unit tests for backend/app/ai/json_parser.py.
"""
import pytest

from app.ai.json_parser import extract_json, build_partial_analysis
from app.core.exceptions import JSONParseError


class TestExtractJson:
    def test_clean_json_string(self):
        result = extract_json('{"key": "value"}')
        assert result == {"key": "value"}

    def test_markdown_json_fence(self):
        raw = '```json\n{"incident_type": "fire"}\n```'
        result = extract_json(raw)
        assert result == {"incident_type": "fire"}

    def test_plain_code_fence(self):
        raw = '```\n{"incident_type": "fire"}\n```'
        result = extract_json(raw)
        assert result == {"incident_type": "fire"}

    def test_json_embedded_in_prose(self):
        raw = 'Here is the analysis: {"key": "val"} End of response.'
        result = extract_json(raw)
        assert result == {"key": "val"}

    def test_fence_with_preamble(self):
        raw = 'Sure, here is the JSON:\n```json\n{"a": 1, "b": 2}\n```\nHope that helps!'
        result = extract_json(raw)
        assert result == {"a": 1, "b": 2}

    def test_nested_json(self):
        raw = '{"outer": {"inner": "value"}, "list": [1, 2, 3]}'
        result = extract_json(raw)
        assert result == {"outer": {"inner": "value"}, "list": [1, 2, 3]}

    def test_nested_json_in_prose(self):
        raw = 'Analysis result: {"outer": {"inner": "value"}} done.'
        result = extract_json(raw)
        assert result == {"outer": {"inner": "value"}}

    def test_raises_json_parse_error_on_garbage(self):
        with pytest.raises(JSONParseError):
            extract_json("This is not JSON at all")

    def test_raises_json_parse_error_on_empty(self):
        with pytest.raises(JSONParseError):
            extract_json("")

    def test_raises_json_parse_error_on_array(self):
        # Top-level arrays are not dicts — should raise
        with pytest.raises(JSONParseError):
            extract_json("[1, 2, 3]")


class TestBuildPartialAnalysis:
    def test_returns_correct_incident_type(self):
        analysis = build_partial_analysis("raw", ValueError("parse error"))
        assert analysis.incident_type == "other_unknown"

    def test_needs_human_review_is_true(self):
        analysis = build_partial_analysis("raw", ValueError("parse error"))
        assert analysis.needs_human_review is True

    def test_priority_suggestion(self):
        analysis = build_partial_analysis("raw", ValueError("parse error"))
        assert analysis.priority_suggestion == "uncertain_incomplete"

    def test_uncertainties_contain_error_message(self):
        err = ValueError("unexpected token")
        analysis = build_partial_analysis("my raw text", err)
        assert any("unexpected token" in u for u in analysis.uncertainties)

    def test_uncertainties_contain_raw_text(self):
        analysis = build_partial_analysis("my raw text", ValueError("err"))
        assert any("my raw text" in u for u in analysis.uncertainties)

    def test_raw_text_truncated_to_500_chars(self):
        long_raw = "x" * 1000
        analysis = build_partial_analysis(long_raw, ValueError("err"))
        raw_entry = next(u for u in analysis.uncertainties if "Raw AI response" in u)
        # The stored raw portion should be at most 500 chars of the original
        assert len(raw_entry) <= len("Raw AI response: ") + 500

    def test_missing_information_set(self):
        analysis = build_partial_analysis("raw", ValueError("err"))
        assert len(analysis.missing_information) > 0
        assert "AI extraction failed" in analysis.missing_information[0]

    def test_optional_fields_are_none(self):
        analysis = build_partial_analysis("raw", ValueError("err"))
        assert analysis.location_text is None
        assert analysis.caller_name is None
        assert analysis.caller_phone is None
        assert analysis.people_involved is None
        assert analysis.injuries_reported is None

    def test_summary_set(self):
        analysis = build_partial_analysis("raw", ValueError("err"))
        assert "manual review" in analysis.summary.lower()
