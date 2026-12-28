"""Shared input contracts and the booking state used by the agents."""

import re
from datetime import date
from typing import Literal, Self, TypedDict
from uuid import UUID, uuid4

from pydantic import BaseModel, ConfigDict, Field, model_validator


class Turn(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    visit_id: int = Field(gt=0, strict=True, le=2147483647)
    event_id: UUID = Field(default_factory=uuid4)
    kind: Literal["start", "key", "text", "no_answer"] = "text"
    text: str = Field(default="", max_length=500)

    @model_validator(mode="after")
    def validate_input(self) -> Self:
        if "\x00" in self.text:
            raise ValueError("Invalid character in input")
        if self.kind == "text" and not self.text:
            raise ValueError("Enter a customer reply")
        if self.kind == "key" and not re.fullmatch(r"[0-9*#]", self.text):
            raise ValueError("One keypad digit required")
        if self.kind in {"start", "no_answer"} and self.text:
            raise ValueError("Unexpected text")
        return self


class Facts(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    intent: Literal[
        "confirm",
        "cancel",
        "reschedule",
        "details",
        "question",
        "unclear",
        "opt_out",
        "urgent",
        "unavailable",
    ] = "details"
    appliance: str | None = None
    problem: str | None = None
    landmark: str | None = None
    preferred_date: date | None = None
    preferred_slot: int | None = Field(default=None, ge=0, le=23)
    urgency: Literal["urgent", "routine"] | None = None
    notes: str | None = None


class Details(Facts):
    customer_id: int
    visit_id: int
    confirmation_status: str
    missing: list[str] = Field(default_factory=list)
    escalation_reason: str | None = None


class Window(TypedDict):
    tech_id: int
    day: str
    slot: int


class Visit(TypedDict):
    id: int
    customer_id: int
    name: str
    area: str
    tech_id: int | None
    day: str | None
    slot: int | None
    status: str
    pending_intent: Literal["confirm", "reschedule"] | None
    details: dict
    do_not_call: bool
    attempts: int
    invalid_keys: int


class Board(TypedDict):
    tomorrow: str
    visits: list[Visit]
    availability: list[Window]
    waiting: list[dict]
    technicians: list[dict]


class Resolution(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    note: str = Field(min_length=1, max_length=240, pattern=r"^[^\x00]+$")


class DemoResolution(Resolution):
    resolve: UUID


class Session(BaseModel):
    model_config = ConfigDict(extra="forbid")
    actions: list[Turn | DemoResolution] = Field(max_length=32)
