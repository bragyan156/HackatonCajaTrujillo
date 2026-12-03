from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    """Declarative base for ORM models. The SQL migrations own the schema: never ``create_all``."""
