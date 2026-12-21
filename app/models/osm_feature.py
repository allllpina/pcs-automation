from typing import Any, Literal

from pydantic import BaseModel, Field


class OSMFeature(BaseModel):
    source: str = "openstreetmap"
    source_id: str
    source_type: Literal["node", "way", "relation"]

    name: str | None = None
    category: str | None = None

    website: str | None = None
    email: str | None = None
    phone: str | None = None

    city: str | None = None
    street: str | None = None
    house_number: str | None = None
    postcode: str | None = None

    latitude: float | None = None
    longitude: float | None = None

    raw_tags: dict[str, Any] = Field(default_factory=dict)
