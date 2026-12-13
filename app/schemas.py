from pydantic import BaseModel, Field, ConfigDict
from typing import Literal

Priority = Literal["Low", "Medium", "High", "Urgent"]
Status = Literal["Pending", "Approved", "Rejected", "Changes Requested"]

class RequestCreate(BaseModel):
    title: str = Field(min_length=3, max_length=180)
    department: str = "General"
    requester: str = "Demo User"
    vendor: str = "Not specified"
    amount: float = Field(gt=0)
    currency: str = "INR"
    priority: Priority = "Medium"
    purpose: str = ""

class RequestUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=3, max_length=180)
    department: str | None = None
    requester: str | None = None
    vendor: str | None = None
    amount: float | None = Field(default=None, gt=0)
    currency: str | None = None
    priority: Priority | None = None
    purpose: str | None = None

class Decision(BaseModel):
    actor: str = "Finance Manager"
    note: str = ""

class RequestOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    title: str
    department: str
    requester: str
    vendor: str
    amount: float
    currency: str
    priority: str
    status: str
    purpose: str
    created_at: str
    updated_at: str
