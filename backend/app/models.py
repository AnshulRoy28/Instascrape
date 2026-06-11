from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey, func
from sqlalchemy.orm import relationship
from .database import Base

class Post(Base):
    __tablename__ = "posts"

    id = Column(Integer, primary_key=True, index=True)
    company_name = Column(String, nullable=False)
    source = Column(String, nullable=False)
    post_url = Column(String, unique=True, nullable=False, index=True)
    caption = Column(Text, nullable=True)
    posted_at = Column(DateTime, nullable=True)
    collected_at = Column(DateTime, server_default=func.now())

    summary = relationship("Summary", uselist=False, back_populates="post", cascade="all, delete-orphan")

class Summary(Base):
    __tablename__ = "summaries"

    id = Column(Integer, primary_key=True, index=True)
    post_id = Column(Integer, ForeignKey("posts.id", ondelete="CASCADE"), nullable=False)
    category = Column(String, nullable=True)
    summary = Column(Text, nullable=True)
    created_at = Column(DateTime, server_default=func.now())

    post = relationship("Post", back_populates="summary")
