"""Движок SQLAlchemy и фабрика сессий."""

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.core import sqlite  # noqa: F401  импорт регистрирует listener PRAGMA
from app.core.config import settings

_connect_args = {"check_same_thread": False} if settings.database_url.startswith("sqlite") else {}

engine = create_engine(settings.database_url, connect_args=_connect_args)

SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)
