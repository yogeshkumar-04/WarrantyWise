"""Request validation and warranty date rules."""
import calendar
from datetime import date
from typing import Literal, Optional
from pydantic import BaseModel, ConfigDict, Field, field_validator

class Base(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

class Login(Base):
    email: str = Field(pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$", max_length=120)
    password: str = Field(min_length=8, max_length=100)

class Register(Login):
    name: str = Field(min_length=2, max_length=60)

class Profile(Base):
    name: str = Field(min_length=2, max_length=60)
    current_password: str = ""
    new_password: str = Field("", max_length=100)

def not_future(value: date):
    if value > date.today():
        raise ValueError("Date cannot be in the future")
    return value

class Product(Base):
    name: str = Field(min_length=1, max_length=100)
    category: str = Field(min_length=1, max_length=50)
    brand: str = ""
    model: str = ""
    serial: str = ""
    purchase_date: date
    price: Optional[float] = Field(None, ge=0)
    duration: int = Field(ge=1, le=600)
    unit: Literal["months", "years"]
    seller: str = ""
    notes: str = Field("", max_length=1000)
    _date = field_validator("purchase_date")(not_future)

class Service(Base):
    service_date: date
    centre: str = Field(min_length=1, max_length=100)
    description: str = Field(min_length=1, max_length=1000)
    cost: float = Field(0, ge=0)
    status: Literal["Pending", "In progress", "Completed"]
    notes: str = Field("", max_length=1000)
    _date = field_validator("service_date")(not_future)

def expiry(start: date, duration: int, unit: str) -> date:
    """Add calendar months; 31 Jan + 1 month becomes the last day of February."""
    total = start.month - 1 + duration * (12 if unit == "years" else 1)
    year, month = start.year + total // 12, total % 12 + 1
    return date(year, month, min(start.day, calendar.monthrange(year, month)[1]))

def with_status(row) -> dict:
    """Status is worked out from today's date every time, never stored."""
    p = dict(row)
    days = (date.fromisoformat(p["expiry_date"]) - date.today()).days
    p["days_left"] = days
    p["status"] = "expired" if days < 0 else "expiring" if days <= 30 else "active"
    p["reminder"] = None if not 0 <= days <= 30 else 7 if days <= 7 else 15 if days <= 15 else 30
    return p
