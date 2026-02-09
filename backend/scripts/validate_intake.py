#!/usr/bin/env python3
"""Validates an intake YAML configuration file against the Pydantic schema.

This script is used to check customer-provided YAML files for errors before
deploying them. It loads the YAML, runs it through the IntakeConfig Pydantic
model, and performs additional semantic checks (duplicate IDs, orphaned
question references in steps, missing field_aggregation entries, etc.).

Usage:
    python scripts/validate_intake.py path/to/intake.yaml
    python scripts/validate_intake.py configs/product_feature_intake.yaml
    python scripts/validate_intake.py configs/*.yaml      # validate all

Exit codes:
    0 — All checks passed (may have warnings)
    1 — Validation errors found
    2 — File not found or not readable
"""

import sys
from pathlib import Path

import yaml
from pydantic import ValidationError

# Add the backend root to sys.path so we can import the app models
BACKEND_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND_ROOT))

from app.models.intake_config import IntakeConfig  # noqa: E402

# ---------------------------------------------------------------------------
# ANSI color helpers for terminal output
# ---------------------------------------------------------------------------

RED = "\033[91m"
YELLOW = "\033[93m"
GREEN = "\033[92m"
CYAN = "\033[96m"
BOLD = "\033[1m"
DIM = "\033[2m"
RESET = "\033[0m"


def _error(msg: str) -> str:
    return f"  {RED}ERROR{RESET}  {msg}"


def _warn(msg: str) -> str:
    return f"  {YELLOW}WARN {RESET}  {msg}"


def _ok(msg: str) -> str:
    return f"  {GREEN}OK   {RESET}  {msg}"


def _info(msg: str) -> str:
    return f"  {CYAN}INFO {RESET}  {msg}"


# ---------------------------------------------------------------------------
# Validation logic
# ---------------------------------------------------------------------------


def validate_yaml_syntax(file_path: Path) -> tuple[dict | None, list[str]]:
    """Parses the YAML file and returns the raw dict plus any syntax errors.

    Args:
        file_path: Path to the YAML file.

    Returns:
        A tuple of (parsed_dict_or_None, list_of_error_strings).
    """
    errors: list[str] = []
    try:
        with open(file_path, "r", encoding="utf-8") as f:
            data = yaml.safe_load(f)
    except yaml.YAMLError as exc:
        if hasattr(exc, "problem_mark"):
            mark = exc.problem_mark
            errors.append(
                f"YAML syntax error at line {mark.line + 1}, column {mark.column + 1}: "
                f"{exc.problem}"
            )
        else:
            errors.append(f"YAML syntax error: {exc}")
        return None, errors

    if not isinstance(data, dict):
        errors.append(
            f"Expected a YAML mapping (dict) at the top level, got {type(data).__name__}. "
            f"The file should start with 'product: ...' not a list or scalar."
        )
        return None, errors

    return data, errors


def validate_schema(data: dict) -> tuple[IntakeConfig | None, list[str]]:
    """Validates the parsed YAML dict against the IntakeConfig Pydantic model.

    Args:
        data: The parsed YAML dict.

    Returns:
        A tuple of (IntakeConfig_or_None, list_of_error_strings).
    """
    errors: list[str] = []
    try:
        config = IntakeConfig(**data)
        return config, errors
    except ValidationError as exc:
        for err in exc.errors():
            location = " → ".join(str(loc) for loc in err["loc"])
            msg = err["msg"]
            errors.append(f"[{location}] {msg}")
        return None, errors


def check_semantic_issues(
    config: IntakeConfig,
) -> tuple[list[str], list[str]]:
    """Performs additional semantic checks beyond the Pydantic schema.

    Checks for issues that are valid according to the schema but are likely
    mistakes in a real intake config (duplicate IDs, orphaned references,
    missing aggregation rules, etc.).

    Args:
        config: The validated IntakeConfig instance.

    Returns:
        A tuple of (error_strings, warning_strings).
    """
    errors: list[str] = []
    warnings: list[str] = []

    question_ids = [q.id for q in config.questions]

    # --- Duplicate question IDs ---
    seen_ids: set[str] = set()
    for q_id in question_ids:
        if q_id in seen_ids:
            errors.append(
                f'Duplicate question ID "{q_id}". '
                f"Each question must have a unique ID."
            )
        seen_ids.add(q_id)

    # --- Step validation ---
    if config.steps:
        step_ids: set[str] = set()
        all_step_question_ids: list[str] = []

        for step in config.steps:
            # Duplicate step IDs
            if step.id in step_ids:
                errors.append(
                    f'Duplicate step ID "{step.id}". '
                    f"Each step must have a unique ID."
                )
            step_ids.add(step.id)

            # Step references questions that don't exist
            for q_id in step.question_ids:
                if q_id not in question_ids:
                    errors.append(
                        f'Step "{step.id}" references question "{q_id}" '
                        f"which does not exist in the questions list."
                    )
                all_step_question_ids.append(q_id)

            # Empty step
            if not step.question_ids:
                warnings.append(
                    f'Step "{step.id}" has no question_ids. '
                    f"It will appear in the step indicator but have no questions."
                )

        # Questions not assigned to any step
        unassigned = [
            q_id for q_id in question_ids if q_id not in all_step_question_ids
        ]
        if unassigned:
            warnings.append(
                f"Questions not assigned to any step: {unassigned}. "
                f"These questions will still be asked but won't appear in the "
                f"step indicator."
            )

        # Question assigned to multiple steps
        seen_in_steps: set[str] = set()
        for step in config.steps:
            for q_id in step.question_ids:
                if q_id in seen_in_steps:
                    warnings.append(
                        f'Question "{q_id}" appears in multiple steps. '
                        f"It should belong to exactly one step."
                    )
                seen_in_steps.add(q_id)

    # --- Field aggregation checks ---
    # Find platform_fields that have multiple questions mapping to them
    field_to_questions: dict[str, list[str]] = {}
    for q in config.questions:
        field_to_questions.setdefault(q.platform_field, []).append(q.id)

    multi_mapped_fields = {
        field: q_ids
        for field, q_ids in field_to_questions.items()
        if len(q_ids) > 1
    }

    if multi_mapped_fields:
        aggregation = config.field_aggregation or {}
        for field, q_ids in multi_mapped_fields.items():
            if field not in aggregation:
                errors.append(
                    f'Multiple questions ({", ".join(q_ids)}) map to platform_field '
                    f'"{field}" but no field_aggregation rule is defined for it. '
                    f"Add a field_aggregation entry with a separator and template."
                )
            else:
                # Check that template references the right question IDs
                template = aggregation[field].template
                for q_id in q_ids:
                    placeholder = "{" + q_id + "}"
                    if placeholder not in template:
                        warnings.append(
                            f'field_aggregation["{field}"].template does not '
                            f'reference {{{q_id}}}. Question "{q_id}" maps to '
                            f'this field but its answer won\'t appear in the '
                            f"aggregated output."
                        )

    # Check for field_aggregation entries that reference non-existent fields
    if config.field_aggregation:
        for field_name in config.field_aggregation:
            if field_name not in field_to_questions:
                warnings.append(
                    f'field_aggregation defines a rule for "{field_name}" but '
                    f"no question maps to that platform_field. "
                    f"This rule will never be used."
                )

    # --- Question-level warnings ---
    for q in config.questions:
        # Text questions with options (likely meant to be dropdown)
        if q.type == "text" and q.options:
            warnings.append(
                f'Question "{q.id}" is type "text" but has options defined. '
                f'Did you mean type "dropdown" or "multi-select"?'
            )

        # Very short min_length
        if q.criteria.min_length is not None and q.criteria.min_length < 10:
            warnings.append(
                f'Question "{q.id}" has min_length={q.criteria.min_length} '
                f"which is very short. Most text answers need at least 20-50 "
                f"characters to be meaningful."
            )

        # Multi-select with max_selections=1 (should be dropdown)
        if (
            q.type == "multi-select"
            and q.criteria.max_selections is not None
            and q.criteria.max_selections == 1
        ):
            warnings.append(
                f'Question "{q.id}" is "multi-select" with max_selections=1. '
                f'Consider using type "dropdown" instead.'
            )

        # Dropdown with only 1 option
        if q.type == "dropdown" and q.options and len(q.options) == 1:
            warnings.append(
                f'Question "{q.id}" is a dropdown with only 1 option. '
                f"The user has no choice — consider making this a text field "
                f"or adding more options."
            )

    # --- General warnings ---
    if not config.description:
        warnings.append(
            "No 'description' set. The catalog card will show no description text."
        )

    if not config.icon:
        warnings.append(
            "No 'icon' set. The catalog card will use the default 'file-text' icon."
        )

    if len(config.questions) == 0:
        errors.append("No questions defined. An intake must have at least one question.")

    if len(config.questions) > 20:
        warnings.append(
            f"This intake has {len(config.questions)} questions. "
            f"Consider keeping intakes under 15 questions for a good user experience."
        )

    if config.steps and len(config.questions) < 4:
        warnings.append(
            f"Steps are defined but there are only {len(config.questions)} questions. "
            f"Steps are most useful with 4+ questions."
        )

    return errors, warnings


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------


def validate_file(file_path: Path) -> bool:
    """Validates a single YAML file. Returns True if valid (no errors).

    Args:
        file_path: Path to the YAML file to validate.

    Returns:
        True if the file passed validation (may have warnings), False if errors found.
    """
    print(f"\n{BOLD}{'=' * 70}{RESET}")
    print(f"{BOLD}  Validating: {file_path.name}{RESET}")
    print(f"{BOLD}{'=' * 70}{RESET}")
    print(f"{DIM}  File: {file_path}{RESET}")
    print()

    all_errors: list[str] = []
    all_warnings: list[str] = []

    # Phase 1: YAML syntax
    print(f"  {BOLD}Phase 1: YAML Syntax{RESET}")
    data, yaml_errors = validate_yaml_syntax(file_path)
    if yaml_errors:
        for err in yaml_errors:
            print(_error(err))
        all_errors.extend(yaml_errors)
        _print_summary(file_path.name, all_errors, all_warnings)
        return False
    print(_ok("YAML syntax is valid"))
    print()

    # Phase 2: Schema validation (Pydantic)
    print(f"  {BOLD}Phase 2: Schema Validation{RESET}")
    config, schema_errors = validate_schema(data)
    if schema_errors:
        for err in schema_errors:
            print(_error(err))
        all_errors.extend(schema_errors)
        _print_summary(file_path.name, all_errors, all_warnings)
        return False
    print(_ok("Schema validation passed"))
    print()

    # Phase 3: Semantic checks
    print(f"  {BOLD}Phase 3: Semantic Checks{RESET}")
    semantic_errors, semantic_warnings = check_semantic_issues(config)

    if semantic_errors:
        for err in semantic_errors:
            print(_error(err))
        all_errors.extend(semantic_errors)

    if semantic_warnings:
        for warn in semantic_warnings:
            print(_warn(warn))
        all_warnings.extend(semantic_warnings)

    if not semantic_errors and not semantic_warnings:
        print(_ok("All semantic checks passed"))
    elif not semantic_errors:
        print(_ok("No semantic errors (warnings only)"))
    print()

    # Phase 4: Summary
    print(f"  {BOLD}Phase 4: Config Summary{RESET}")
    _print_config_summary(config)
    print()

    _print_summary(file_path.name, all_errors, all_warnings)
    return len(all_errors) == 0


def _print_config_summary(config: IntakeConfig) -> None:
    """Prints a human-readable summary of the validated config.

    Args:
        config: The validated IntakeConfig instance.
    """
    required_count = sum(1 for q in config.questions if q.required)
    optional_count = len(config.questions) - required_count

    print(_info(f"Product:     {config.product}"))
    print(_info(f"Enabled:     {config.enabled}"))
    print(_info(f"Platform:    {config.platform.type}"))
    print(_info(f"Questions:   {len(config.questions)} total ({required_count} required, {optional_count} optional)"))

    if config.steps:
        step_names = [s.name for s in config.steps]
        print(_info(f"Steps:       {len(config.steps)} — {', '.join(step_names)}"))
    else:
        print(_info("Steps:       None (progress bar only, no step indicator)"))

    q_types = {}
    for q in config.questions:
        q_types[q.type] = q_types.get(q.type, 0) + 1
    type_summary = ", ".join(f"{count} {t}" for t, count in sorted(q_types.items()))
    print(_info(f"Q types:     {type_summary}"))

    if config.field_aggregation:
        agg_fields = list(config.field_aggregation.keys())
        print(_info(f"Aggregation: {', '.join(agg_fields)}"))


def _print_summary(
    filename: str,
    errors: list[str],
    warnings: list[str],
) -> None:
    """Prints the final pass/fail summary.

    Args:
        filename: The name of the validated file.
        errors: List of error messages.
        warnings: List of warning messages.
    """
    print(f"  {BOLD}{'─' * 50}{RESET}")

    if errors:
        print(
            f"  {RED}{BOLD}FAILED{RESET}  {filename} — "
            f"{len(errors)} error(s), {len(warnings)} warning(s)"
        )
    elif warnings:
        print(
            f"  {YELLOW}{BOLD}PASSED{RESET}  {filename} — "
            f"0 errors, {len(warnings)} warning(s)"
        )
    else:
        print(
            f"  {GREEN}{BOLD}PASSED{RESET}  {filename} — "
            f"No errors, no warnings"
        )


def main() -> None:
    """Entry point — validates one or more YAML files from command-line args."""
    if len(sys.argv) < 2:
        print(f"{BOLD}Usage:{RESET} python scripts/validate_intake.py <file.yaml> [file2.yaml ...]")
        print()
        print("  Validates intake YAML configuration files against the Pydantic schema")
        print("  and performs semantic checks for common mistakes.")
        print()
        print(f"{BOLD}Examples:{RESET}")
        print("  python scripts/validate_intake.py app/configs/product_feature_intake.yaml")
        print("  python scripts/validate_intake.py app/configs/*.yaml")
        sys.exit(2)

    files = [Path(arg) for arg in sys.argv[1:]]
    results: dict[str, bool] = {}

    for file_path in files:
        if not file_path.exists():
            print(f"\n{RED}ERROR:{RESET} File not found: {file_path}")
            results[str(file_path)] = False
            continue

        if not file_path.suffix.lower() in (".yaml", ".yml"):
            print(f"\n{YELLOW}SKIP:{RESET} Not a YAML file: {file_path}")
            continue

        # Skip template files (prefixed with _)
        if file_path.stem.startswith("_"):
            print(f"\n{DIM}SKIP: Template file: {file_path.name}{RESET}")
            continue

        results[file_path.name] = validate_file(file_path)

    # Final summary for multi-file runs
    if len(results) > 1:
        print(f"\n{BOLD}{'=' * 70}{RESET}")
        print(f"{BOLD}  Overall Summary: {len(results)} file(s) validated{RESET}")
        print(f"{BOLD}{'=' * 70}{RESET}")
        for name, passed in results.items():
            status = f"{GREEN}PASSED{RESET}" if passed else f"{RED}FAILED{RESET}"
            print(f"  {status}  {name}")

    failed = sum(1 for v in results.values() if not v)
    sys.exit(1 if failed > 0 else 0)


if __name__ == "__main__":
    main()
