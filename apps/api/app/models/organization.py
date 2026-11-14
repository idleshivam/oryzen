from datetime import datetime

from sqlalchemy import DateTime, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class Organization(Base):
    __tablename__ = "organizations"

    id: Mapped[int] = mapped_column(
        primary_key=True
    )

    name: Mapped[str] = mapped_column(
        String(255),
        nullable=False
    )

    code: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
        unique=True,
        index=True
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=datetime.utcnow,
        nullable=False
    )

    employees: Mapped[list["Employee"]] = relationship(
        back_populates="organization"
    )

    customers: Mapped[list["Customer"]] = relationship(
        back_populates="organization"
    )

    jobs: Mapped[list["Job"]] = relationship(
        back_populates="organization"
    )
    roles: Mapped[list["Role"]] = relationship(
    back_populates="organization"
    )
