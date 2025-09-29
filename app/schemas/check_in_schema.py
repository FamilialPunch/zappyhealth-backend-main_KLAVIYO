from pydantic import BaseModel, Field, validator
from datetime import datetime
from typing import Optional, Union

class CheckInSchema(BaseModel):
    date: datetime
    weight: Optional[Union[int, float]] = Field(None, description="The weight of the client")
    satisfaction: Optional[int] = Field(None, description="Satisfaction level of the client")
    medication: Optional[str] = Field(None, description="Medication name")
    last_vial_used: Union[int, str] = Field(..., description="Identifier for the last vial used")
    adjusted_dose: Optional[Union[int, float]] = Field(None, description="Adjusted dose for the client")
    adjusted_units: Optional[Union[int, float]] = Field(None, description="Adjusted units for the client")

    @validator('date', pre=True)
    def parse_order_date(cls, value):
        if isinstance(value, str):
            try:
                return datetime.strptime(value, '%m/%d/%Y')
            except ValueError:
                raise ValueError(f"Date '{value}' does not match format '%m/%d/%Y'")
        return value

    class ConfigDict:
        from_attributes = True