from typing import Any, Dict, List, Literal
from pydantic import BaseModel, ConfigDict, Field, field_validator


class InterpreterInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    context: Dict[str, Any] = Field(default_factory=dict)
    user_request: str = Field(min_length=1, max_length=20_000)

    @field_validator("user_request")
    @classmethod
    def request_must_contain_text(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("user_request must contain non-whitespace text")
        return value


class TaskObject(BaseModel):
    model_config = ConfigDict(extra="forbid")

    original_prompt: str
    normalized_request: str

    intent: Literal[
        "CONVERSE",
        "QUESTION",
        "SEARCH",
        "EXPLAIN",
        "ANALYZE",
        "CREATE",
        "MODIFY",
        "DELETE",
        "PLAN",
        "EXECUTE",
        "TROUBLESHOOT",
        "SUMMARIZE",
        "TRANSLATE",
        "CLASSIFY",
    ]

    entities: List[str]
    constraints: List[str]
    resolved_references: List[str]
    unresolved_references: List[str]
    missing_context: List[str]
    language: str
    confidence: float = Field(ge=0.0, le=1.0)
