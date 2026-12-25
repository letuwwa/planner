from calendar import monthrange
from datetime import date

from sqlalchemy import CheckConstraint, Index, String
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    pass


class Task(Base):
    """Something ongoing, with no deadline or finish line, such as doing sport."""

    __tablename__ = "task"

    id: Mapped[int] = mapped_column(primary_key=True)
    title: Mapped[str] = mapped_column(String(200))


class Event(Base):
    """A one-time event on a day, or on any day of a month when day is empty."""

    __tablename__ = "event"
    __table_args__ = (
        CheckConstraint("month BETWEEN 1 AND 12", name="event_month_valid"),
        CheckConstraint("day BETWEEN 1 AND 31", name="event_day_valid"),
        Index("event_year_month", "year", "month"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    title: Mapped[str] = mapped_column(String(200))
    year: Mapped[int]
    month: Mapped[int]
    day: Mapped[int | None]

    @property
    def last_day(self) -> date:
        """The event is outdated once this day has passed."""
        day = self.day or monthrange(self.year, self.month)[1]
        return date(self.year, self.month, day)
