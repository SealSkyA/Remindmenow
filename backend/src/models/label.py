from sqlalchemy import Column, Integer, String, Text, DateTime, Boolean, ForeignKey, UniqueConstraint, func
from sqlalchemy.orm import relationship
from ..database import Base

class LabelCategory(Base):
    __tablename__ = "label_categories"

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    name = Column(String(50), nullable=False)
    color = Column(String(7), default="#1677ff")

    user = relationship("User", backref="label_categories")

class MemoLabel(Base):
    __tablename__ = "memo_labels"

    memo_id = Column(Integer, ForeignKey("memos.id"), primary_key=True)
    label_id = Column(Integer, ForeignKey("label_categories.id"), primary_key=True)

    label = relationship("LabelCategory", backref="memo_labels")

class DndSetting(Base):
    __tablename__ = "dnd_settings"

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, unique=True)
    is_enabled = Column(Boolean, default=False)
    start_time = Column(String(5), nullable=True)
    end_time = Column(String(5), nullable=True)

    user = relationship("User", backref="dnd_setting", uselist=False)

class RefreshToken(Base):
    __tablename__ = "refresh_tokens"

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    token_hash = Column(String(255), unique=True, nullable=False)
    expires_at = Column(DateTime, nullable=False)
    created_at = Column(DateTime, default=func.now())
