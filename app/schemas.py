from datetime import datetime
from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_serializer, field_validator


class Register(BaseModel):
    name: str = Field(min_length=2, max_length=100)
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)


class Login(BaseModel):
    email: EmailStr
    password: str


class EventInput(BaseModel):
    code: str = Field(min_length=2, max_length=40)
    name: str = Field(min_length=2, max_length=160)
    venue: str = Field(min_length=2, max_length=160)
    category: str = Field(min_length=2, max_length=40)
    starts_at: datetime
    price: float = Field(ge=0)
    seats_available: int = Field(ge=0)
    description: str = ""
    image_url: str = ""

    @field_validator("starts_at")
    @classmethod
    def normalize_start_time(cls, value: datetime) -> datetime:
        from datetime import timezone
        return value.replace(tzinfo=timezone.utc) if value.tzinfo is None else value.astimezone(timezone.utc)


class EventOut(EventInput):
    model_config = ConfigDict(from_attributes=True)
    id: int

    @field_serializer("starts_at")
    def serialize_start_time(self, value: datetime) -> str:
        from datetime import timezone
        if value.tzinfo is None:
            value = value.replace(tzinfo=timezone.utc)
        return value.astimezone(timezone.utc).isoformat()


class BookingRequest(BaseModel):
    tickets: int = Field(ge=1)


class SeatRequest(BaseModel):
    seats: int = Field(ge=1)


class BookingOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    event_id: int
    tickets: int
    total_price: float
    booked_at: datetime
    status: str

    @field_serializer("booked_at")
    def serialize_booked_at(self, value: datetime) -> str:
        from datetime import timezone
        if value.tzinfo is None:
            value = value.replace(tzinfo=timezone.utc)
        return value.astimezone(timezone.utc).isoformat()

