from uuid import UUID
from pydantic import BaseModel, Field, model_validator


class BoxInput(BaseModel):
    frame: int = Field(ge=0)
    label: str = Field(min_length=1, max_length=80)
    x: float = Field(ge=0, le=1, allow_inf_nan=False)
    y: float = Field(ge=0, le=1, allow_inf_nan=False)
    w: float = Field(gt=0, le=1, allow_inf_nan=False)
    h: float = Field(gt=0, le=1, allow_inf_nan=False)
    version: int | None = Field(default=None, ge=1)

    @model_validator(mode="after")
    def valid_bounds(self):
        if self.x + self.w > 1.000001 or self.y + self.h > 1.000001:
            raise ValueError("Box must fit inside the frame.")
        if not self.label.strip():
            raise ValueError("Label cannot be blank.")
        return self


class BoxRecord(BoxInput):
    id: UUID
    video_id: UUID

