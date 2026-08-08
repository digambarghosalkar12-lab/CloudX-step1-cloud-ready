import json

from src import interpreter
from src.config import RuntimeConfig
from src.models import InterpreterInput


def test_ollama_provider_and_contract(monkeypatch):
    expected = {
        "original_prompt": "explain CloudX",
        "normalized_request": "Explain CloudX.",
        "intent": "EXPLAIN",
        "entities": ["CloudX"],
        "constraints": [],
        "resolved_references": [],
        "unresolved_references": [],
        "missing_context": [],
        "language": "en",
        "confidence": 0.99,
    }

    class Response:
        def raise_for_status(self):
            return None

        def json(self):
            return {"response": json.dumps(expected)}

    monkeypatch.setattr(
        interpreter,
        "get_runtime_config",
        lambda: RuntimeConfig(endpoint="http://ollama", model="cloudx-interpreter"),
    )
    monkeypatch.setattr(interpreter.requests, "post", lambda *args, **kwargs: Response())

    result = interpreter.interpret_request(
        InterpreterInput(user_request="explain CloudX")
    )
    assert result.intent == "EXPLAIN"
    assert result.original_prompt == "explain CloudX"


def test_model_cannot_change_original_prompt(monkeypatch):
    task = {
        "original_prompt": "different",
        "normalized_request": "Explain CloudX.",
        "intent": "EXPLAIN",
        "entities": [],
        "constraints": [],
        "resolved_references": [],
        "unresolved_references": [],
        "missing_context": [],
        "language": "en",
        "confidence": 0.9,
    }
    monkeypatch.setattr(interpreter, "get_runtime_config", lambda: RuntimeConfig())
    monkeypatch.setattr(interpreter, "_ollama", lambda request, config: json.dumps(task))

    try:
        interpreter.interpret_request(InterpreterInput(user_request="explain CloudX"))
    except interpreter.InterpreterError as exc:
        assert "preserve" in str(exc)
    else:
        raise AssertionError("contract violation was accepted")
