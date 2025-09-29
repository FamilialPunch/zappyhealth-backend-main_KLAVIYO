from pydantic import BaseModel, Field, Field, validator
from datetime import datetime
from typing import Optional, Union

class OrderSchema(BaseModel):
    order_date: datetime = Field(..., description="The date when the order was placed.")
    vial_size: Union[int, float] = Field(..., description="The size of the vial used for the order.")
    initial_dose: Union[int, float] = Field(..., description="The initial dose of the medication.")
    units: Optional[int] = Field(None, description="The number of units ordered, if applicable.")
    status: str = Field("Pending", description="The current status of the order.")
    pharmacy: Optional[str] = Field(None, description="The name of the pharmacy handling the order.")
    medication: Optional[str] = Field(None, description="The name of the medication ordered.")

    @validator('order_date', pre=True)
    def parse_order_date(cls, value):
        if isinstance(value, str):
            try:
                return datetime.strptime(value, '%m/%d/%Y')
            except ValueError:
                raise ValueError(f"Date '{value}' does not match format '%m/%d/%Y'")
        return value


    class ConfigDict:
        from_attributes = True
