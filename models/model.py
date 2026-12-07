from sqlalchemy import Integer, String, JSON
from sqlalchemy.orm import Mapped, mapped_column

from database.connection import Base

class MinutesModel(Base):
    __tablename__ = "minutes"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    date: Mapped[str] = mapped_column(String(100))
    title: Mapped[str] = mapped_column(String(255))
    attendee: Mapped[list[str]] = mapped_column(JSON)
    content: Mapped[list[dict]] = mapped_column(JSON)