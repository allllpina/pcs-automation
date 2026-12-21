from typing import Literal
from uuid import UUID, uuid4

from pydantic import BaseModel, Field

BusinessCategory = Literal[
    "hotel",
    "guest_house",
    "hostel",
    "other",
]


class Business(BaseModel):
    id: UUID = Field(default_factory=uuid4)

    name: str
    category: BusinessCategory = "other"
    source_id: str
    source_type: Literal["node", "way", "relation"]

    website: str | None = None
    email: str | None = None
    phone: str | None = None

    city: str | None = None
    address: str | None = None
    postcode: str | None = None

    latitude: float | None = None
    longitude: float | None = None

    source: str = "openstreetmap"
