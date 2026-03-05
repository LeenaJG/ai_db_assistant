#All tables will inherit from this Base and This is required for SQLAlchemy ORM.

from sqlalchemy.orm import declarative_base

Base = declarative_base()