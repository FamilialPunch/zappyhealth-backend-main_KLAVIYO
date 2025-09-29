from pydantic import BaseModel, Field, UUID4, validator, field_validator
from typing import Optional

class RenewalRequestCreate(BaseModel):
    client_record_id: str = Field(..., min_length=24, max_length=24)
    package_id: UUID4
    pb_invoice_id: Optional[UUID4] = None
    order_id: Optional[UUID4] = None
    created_by_user_id: UUID4
    status: Optional[str] = Field(default="pending")
    dose: Optional[float] = Field(default=None)
    message_to_patient: str
    creator: str = Field(default="Provider")

    @field_validator("dose", mode="before")
    def empty_string_to_none(cls, v):
        if v == "" or v is None:
            return None
        return v

    @validator('status')
    def status_must_be_valid(cls, v):
        allowed_statuses = {"pending", "invoiced", "paid", "completed"}
        if v not in allowed_statuses:
            raise ValueError(f"Status must be one of {allowed_statuses}")
        return v

class RenewalRequestUpdate(BaseModel):
    package_id: Optional[UUID4] = None
    dose: float
    message_to_patient: str