from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, EmailStr, Field, StringConstraints
from typing_extensions import Annotated

Priority = Literal["Low", "Medium", "High", "Urgent"]
Status = Literal["Open", "In Progress", "Awaiting Customer", "Resolved", "Closed"]
Category = Literal["Billing", "Technical", "Account", "General"]
ShortText = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=120)]
DescriptionText = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=10000)]
CommentText = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=5000)]


class LoginBody(BaseModel):
    model_config = ConfigDict(extra="forbid")

    email: EmailStr
    password: Annotated[str, StringConstraints(min_length=1, max_length=200)]


class TicketCreateBody(BaseModel):
    model_config = ConfigDict(extra="forbid")

    title: ShortText
    description: DescriptionText
    customerName: ShortText | None = None
    customerEmail: EmailStr | None = None
    priority: Priority
    category: Category


class TicketPatchBody(BaseModel):
    model_config = ConfigDict(extra="forbid", populate_by_name=True)

    status: Status | None = None
    priority: Priority | None = None
    assigned_to: UUID | None = Field(default=None, alias="assignedTo")


class CommentBody(BaseModel):
    model_config = ConfigDict(extra="forbid")

    body: CommentText
