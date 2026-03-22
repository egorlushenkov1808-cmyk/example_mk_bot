from datetime import datetime, date, time
from decimal import Decimal

from sqlalchemy import (
    BigInteger, Boolean, Column, Date, DateTime,
    ForeignKey, Integer, Numeric, String, Text, Time,
)
from sqlalchemy.orm import DeclarativeBase, relationship


class Base(DeclarativeBase):
    pass


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, autoincrement=True)
    telegram_id = Column(BigInteger, unique=True, nullable=False, index=True)
    first_name = Column(String(100), nullable=False)
    last_name = Column(String(100), nullable=True)
    username = Column(String(100), nullable=True)
    phone = Column(String(20), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    registrations = relationship("Registration", back_populates="user", lazy="selectin")


class Admin(Base):
    __tablename__ = "admins"

    id = Column(Integer, primary_key=True, autoincrement=True)
    telegram_id = Column(BigInteger, unique=True, nullable=False)
    added_at = Column(DateTime, default=datetime.utcnow)


class Category(Base):
    __tablename__ = "categories"

    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(100), nullable=False)
    emoji = Column(String(10), default="🎨")

    workshops = relationship("Workshop", back_populates="category", lazy="selectin")


class Workshop(Base):
    __tablename__ = "workshops"

    id = Column(Integer, primary_key=True, autoincrement=True)
    title = Column(String(200), nullable=False)
    description = Column(Text, nullable=True)
    category_id = Column(Integer, ForeignKey("categories.id"), nullable=False)
    master_name = Column(String(100), nullable=True)
    price = Column(Numeric(10, 2), default=Decimal("0"))
    duration_minutes = Column(Integer, default=90)
    photo_file_id = Column(String(500), nullable=True)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    category = relationship("Category", back_populates="workshops", lazy="selectin")
    sessions = relationship("Session", back_populates="workshop", lazy="selectin")


class Session(Base):
    __tablename__ = "sessions"

    id = Column(Integer, primary_key=True, autoincrement=True)
    workshop_id = Column(Integer, ForeignKey("workshops.id"), nullable=False)
    date = Column(Date, nullable=False)
    time = Column(Time, nullable=False)
    location = Column(String(300), nullable=True)
    max_participants = Column(Integer, default=10)
    # active | cancelled | completed
    status = Column(String(20), default="active")
    created_at = Column(DateTime, default=datetime.utcnow)

    workshop = relationship("Workshop", back_populates="sessions", lazy="selectin")
    registrations = relationship("Registration", back_populates="session", lazy="selectin")


class Registration(Base):
    __tablename__ = "registrations"

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    session_id = Column(Integer, ForeignKey("sessions.id"), nullable=False)
    client_name = Column(String(100), nullable=False)
    phone = Column(String(20), nullable=False)
    # active | cancelled
    status = Column(String(20), default="active")
    attended = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)

    user = relationship("User", back_populates="registrations", lazy="selectin")
    session = relationship("Session", back_populates="registrations", lazy="selectin")
