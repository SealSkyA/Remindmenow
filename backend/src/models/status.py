from sqlalchemy import Column, Integer, String, Text, DateTime, Boolean, ForeignKey, UniqueConstraint, func
from sqlalchemy.orm import relationship
from ..database import Base

class StatusTemplate(Base):
    __tablename__ = "status_templates"
    __table_args__ = (UniqueConstraint("user_id", "name", name="uq_user_status_name"),)

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    name = Column(String(50), nullable=False)
    color = Column(String(7), default="#1677ff")
    is_preset = Column(Boolean, default=False)
    sort_order = Column(Integer, default=0)

    user = relationship("User", backref="status_templates")
