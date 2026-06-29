from sqlalchemy import Column, Integer, DateTime, func, ForeignKey, UniqueConstraint
from ..database import Base


class UserQuoteRecord(Base):
    __tablename__ = "user_quote_records"

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    quote_index = Column(Integer, nullable=False)
    created_at = Column(DateTime, default=func.now())

    __table_args__ = (
        UniqueConstraint("user_id", "quote_index", name="uq_user_quote"),
    )
