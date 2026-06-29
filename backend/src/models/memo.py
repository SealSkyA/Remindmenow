from sqlalchemy import Column, Integer, String, Text, DateTime, Boolean, ForeignKey, func
from sqlalchemy.orm import relationship
from ..database import Base

class Memo(Base):
    __tablename__ = "memos"

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    title = Column(String(255), nullable=False)
    content = Column(Text, nullable=True)
    start_time = Column(DateTime, nullable=True)
    due_date = Column(DateTime, nullable=False)
    status_id = Column(Integer, ForeignKey("status_templates.id"), nullable=False)
    is_recurring = Column(Boolean, default=False)
    recur_rule = Column(String(500), nullable=True)
    is_deleted = Column(Boolean, default=False, index=True)
    deleted_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())

    user = relationship("User", backref="memos")
    status = relationship("StatusTemplate", backref="memos")
    reminders = relationship("ReminderRule", backref="memo", cascade="all, delete-orphan")
    attachments = relationship("Attachment", backref="memo", cascade="all, delete-orphan")
    comments = relationship("MemoComment", backref="memo", cascade="all, delete-orphan")
    memochannels = relationship("MemoChannel", backref="memo", cascade="all, delete-orphan")
    memolabels = relationship("MemoLabel", backref="memo", cascade="all, delete-orphan")

class ReminderRule(Base):
    __tablename__ = "reminder_rules"

    id = Column(Integer, primary_key=True, autoincrement=True)
    memo_id = Column(Integer, ForeignKey("memos.id"), nullable=False, index=True)
    remind_at = Column(DateTime, nullable=False, index=True)
    is_enabled = Column(Boolean, default=True)
    snoozed_until = Column(DateTime, nullable=True)
    celery_task_id = Column(String(100), nullable=True)
    created_at = Column(DateTime, default=func.now())

class Attachment(Base):
    __tablename__ = "attachments"

    id = Column(Integer, primary_key=True, autoincrement=True)
    memo_id = Column(Integer, ForeignKey("memos.id"), nullable=False)
    file_name = Column(String(255), nullable=False)
    file_url = Column(String(500), nullable=False)
    file_size = Column(Integer, nullable=False)
    created_at = Column(DateTime, default=func.now())

class MemoComment(Base):
    __tablename__ = "memo_comments"

    id = Column(Integer, primary_key=True, autoincrement=True)
    memo_id = Column(Integer, ForeignKey("memos.id"), nullable=False)
    content = Column(Text, nullable=False)
    created_at = Column(DateTime, default=func.now())
