from sqlalchemy import Column, Integer, String, Float, DateTime, UniqueConstraint
from sqlalchemy.sql import func

from app.database import Base


class SharedLocation(Base):
    __tablename__ = "shared_locations"

    id = Column(Integer, primary_key=True, index=True)

    group_id = Column(Integer, nullable=False)

    user_id = Column(String, nullable=False)

    latitude = Column(Float, nullable=False)

    longitude = Column(Float, nullable=False)

    updated_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now()
    )

    __table_args__ = (
        UniqueConstraint(
            "group_id",
            "user_id",
            name="unique_group_user_location"
        ),
    )
