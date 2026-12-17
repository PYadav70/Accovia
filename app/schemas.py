from typing import Any, Literal, Annotated
from pydantic import BaseModel, ConfigDict, Field, StringConstraints

NonBlank = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]

class StrictModel(BaseModel):
    model_config = ConfigDict(extra='forbid', strict=True)

class ToolRequest(StrictModel):
    caller_id: NonBlank
    role: Literal['teen', 'parent', 'coach']
    args: dict[str, Any] = Field(default_factory=dict)

class ListStudentsArgs(StrictModel):
    name: NonBlank | None = None

class StudentArgs(StrictModel):
    student_id: NonBlank

class SessionsArgs(StudentArgs):
    status: Literal['upcoming', 'past'] | None = None

class ProgressArgs(StudentArgs):
    from_date: NonBlank | None = Field(None, alias='from')
    to_date: NonBlank | None = Field(None, alias='to')

class FAQArgs(StrictModel):
    query: NonBlank

class RescheduleArgs(StrictModel):
    session_id: NonBlank
    new_datetime: NonBlank

class EscalateArgs(StudentArgs):
    reason: NonBlank
    summary: NonBlank

class FeedbackArgs(StudentArgs):
    text: NonBlank
