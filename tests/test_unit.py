from src.models import InterpreterInput, TaskObject
from src.reference_validator import validate_references


def _task():
    return TaskObject(
        original_prompt="fix this",
        normalized_request="Troubleshoot the referenced issue.",
        intent="TROUBLESHOOT",
        entities=[],
        constraints=[],
        resolved_references=[],
        unresolved_references=["this"],
        missing_context=["referenced issue"],
        language="en",
        confidence=0.5,
    )


def test_resolves_this_with_active_context():
    request = InterpreterInput(
        context={
            "current_file": "app.py",
            "last_terminal_error": "SyntaxError",
        },
        user_request="fix this",
    )
    result = validate_references(_task(), request)
    assert "this" in result.resolved_references
    assert "this" not in result.unresolved_references
    assert result.missing_context == []
    assert result.confidence >= 0.9


def test_keeps_this_unresolved_without_context():
    request = InterpreterInput(context={}, user_request="fix this")
    result = validate_references(_task(), request)
    assert "this" in result.unresolved_references


def test_does_not_match_this_inside_another_word():
    request = InterpreterInput(
        context={"current_file": "app.py"}, user_request="analyze thisness"
    )
    result = validate_references(_task(), request)
    assert "this" not in result.resolved_references
