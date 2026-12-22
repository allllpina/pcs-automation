from datetime import datetime
from uuid import UUID, uuid4

from sqlalchemy import DateTime, ForeignKey, String, Text, func
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class WebsiteScan(Base):
    __tablename__ = "website_scans"

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)

    business_id: Mapped[UUID] = mapped_column(
        ForeignKey("businesses.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    website_url: Mapped[str] = mapped_column(String(2048), nullable=False)

    extracted_data: Mapped[dict | None] = mapped_column(JSONB)

    status: Mapped[str] = mapped_column(String(30), nullable=False, default="pending")

    http_status: Mapped[int | None]

    error_message: Mapped[str | None] = mapped_column(Text)

    started_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
