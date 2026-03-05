from sqlalchemy import Column, Integer, String, ForeignKey
from app.models.base import Base


class DatabaseConnection(Base):
    __tablename__ = "database_connections"

    id = Column(Integer, primary_key=True, index=True)

    tenant_id = Column(Integer, ForeignKey("tenants.id"))

    db_type = Column(String)  # postgres, mysql, snowflake
    host = Column(String)
    port = Column(Integer)
    database_name = Column(String)

    username = Column(String)
    password = Column(String)