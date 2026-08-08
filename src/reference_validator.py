import re

from .models import InterpreterInput, TaskObject


def _has_active_working_target(context: dict) -> bool:
    # These fields describe one active working target in the current harness.
    return any(
        context.get(key)
        for key in ("current_file", "selected_text", "last_terminal_error")
    )


def validate_references(task: TaskObject, request: InterpreterInput) -> TaskObject:
    """Apply deterministic corrections where the harness has stronger evidence.

    Step 1 remains a request-understanding component. This validator does not
    diagnose, plan, solve, or execute anything.
    """
    context = request.context or {}
    prompt = request.user_request.lower()

    # "this" can be deterministically resolved when the input envelope contains
    # one coherent active working target such as current file/selection/error.
    if re.search(r"\bthis\b", prompt) and _has_active_working_target(context):
        if "this" not in task.resolved_references:
            task.resolved_references.append("this")

        task.unresolved_references = [
            ref for ref in task.unresolved_references if ref.lower() != "this"
        ]

        if not task.unresolved_references:
            task.missing_context = [
                item
                for item in task.missing_context
                if "this" not in item.lower() and "referenc" not in item.lower()
            ]

        task.confidence = max(task.confidence, 0.90)

    return task
