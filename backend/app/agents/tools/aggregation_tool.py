"""Field aggregation tool for mapping answers to platform submission fields.

Maps validated answers from the session state to their corresponding
platform fields (e.g., "description", "priority", "labels"). When
multiple questions map to the same field, the field_aggregation config
controls how they combine — using separators and templates.

This runs as the first step in the submission pipeline, before the
review agent and platform submit tool.
"""


def get_question_by_id(config: dict, question_id: str) -> dict | None:
    """Looks up a question config by its unique ID.

    Searches the config's questions list for a matching ID. Returns
    None if no question matches, which shouldn't happen if the config
    and answers are consistent.

    Args:
        config: The full intake config dict containing a "questions" list.
        question_id: The question ID to look up (e.g., "q1").

    Returns:
        The question config dict if found, or None if no match.
    """
    for question in config.get("questions", []):
        if question["id"] == question_id:
            return question
    return None


def aggregate_fields(state: dict) -> dict:
    """Maps validated answers to platform fields, aggregating where configured.

    Iterates over all stored answers, looks up each question's
    platform_field, and builds the submission payload. Handles three
    special cases:

    1. Skipped questions with None response are omitted entirely
    2. Multiple questions mapping to the same field are concatenated
       using the configured separator
    3. After collection, field_aggregation templates replace {question_id}
       placeholders with actual responses

    Args:
        state: The ADK session state dict containing "config" (with
            questions and field_aggregation) and "answers" (question_id
            → answer record).

    Returns:
        A dict mapping platform field names to their aggregated values,
        ready for the platform adapter's submit() method.
    """
    config = state["config"]
    answers = state.get("answers", {})
    field_aggregation = config.get("field_aggregation", {})
    payload: dict[str, str] = {}

    # First pass: collect all answers into their platform fields
    for question_id, answer in answers.items():
        question_config = get_question_by_id(config, question_id)
        if not question_config:
            continue

        platform_field = question_config["platform_field"]
        response = answer.get("response")

        # Skipped questions with None response are omitted from submission
        if answer.get("skipped") and response is None:
            continue

        response_text = response if response is not None else ""

        if platform_field in payload:
            # Multiple questions map to the same field — concatenate
            agg_config = field_aggregation.get(platform_field, {})
            separator = agg_config.get("separator", "\n\n")
            payload[platform_field] += separator + response_text
        else:
            payload[platform_field] = response_text

    # Second pass: apply templates from field_aggregation
    # Templates use {question_id} placeholders (e.g., "## Problem\n{q1}")
    for field_name, agg_config in field_aggregation.items():
        template = agg_config.get("template")
        if not template or field_name not in payload:
            continue

        rendered = template
        for question_id, answer in answers.items():
            placeholder = f"{{{question_id}}}"
            response = answer.get("response", "")
            rendered = rendered.replace(placeholder, response or "")

        payload[field_name] = rendered

    return payload
