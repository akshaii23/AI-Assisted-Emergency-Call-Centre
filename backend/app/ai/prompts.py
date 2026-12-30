"""Jinja2 prompt templates and static instructions for Ollama interactions."""

# ---------------------------------------------------------------------------
# Safety instruction appended to every Ollama system prompt.
# ---------------------------------------------------------------------------

DISPATCH_FORBIDDEN_INSTRUCTION: str = (
    "IMPORTANT: Never generate any response suggesting that emergency services "
    "have been or will be automatically dispatched. This is a demonstration "
    "system only. No real emergency services are contacted."
)

# ---------------------------------------------------------------------------
# Extraction prompt
# Rendered with: jinja2.Template(EXTRACTION_PROMPT_TEMPLATE).render(transcript=...)
# ---------------------------------------------------------------------------

EXTRACTION_PROMPT_TEMPLATE: str = """\
You are an emergency call analysis assistant. Your task is to extract structured information from the call transcript below.

{{ dispatch_forbidden }}

Return ONLY valid JSON — no markdown, no code fences, no explanation, nothing before or after the JSON object.

Rules:
- Do NOT invent information that is not explicitly stated in the transcript.
- If a field is not mentioned, set its value to null.
- List the names of any fields you could not populate in "missing_information".
- List any ambiguities, contradictions, or uncertain details in "uncertainties".

Transcript:
\"\"\"
{{ transcript }}
\"\"\"

Required output schema:
{
  "incident_type": "<road_accident|medical_emergency|fire|natural_disaster|crime_security|other_unknown>",
  "location_text": "<string or null>",
  "caller_name": "<string or null>",
  "caller_phone": "<string or null>",
  "people_involved": "<string or null>",
  "injuries_reported": "<string or null>",
  "summary": "<concise summary string>",
  "priority_suggestion": "<critical_review|urgent_review|routine_review|uncertain_incomplete>",
  "needs_human_review": true or false,
  "missing_information": ["<field1>", ...],
  "uncertainties": ["<description1>", ...]
}
"""

# ---------------------------------------------------------------------------
# Follow-up prompt
# Rendered with:
#   jinja2.Template(FOLLOWUP_PROMPT_TEMPLATE).render(missing_fields=["field1", ...])
# ---------------------------------------------------------------------------

FOLLOWUP_PROMPT_TEMPLATE: str = """\
You are a calm and professional emergency call assistant. Based on the information provided so far, the following details are still needed:

{% for field in missing_fields %}- {{ field }}
{% endfor %}

Please ask the caller — in a single, natural, polite question — to provide the missing information above. Keep your question brief and reassuring. Do not mention dispatching emergency services, automated systems, or anything about how the information will be used internally.
"""
