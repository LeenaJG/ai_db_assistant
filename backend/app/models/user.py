
#Table name: users-Columns:id (primary key),email (unique),name
from sqlalchemy import Column, Integer, String, ForeignKey
from app.models.base import Base


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String, unique=True, index=True)
    name = Column(String)
    hashed_password = Column(String)

    tenant_id = Column(Integer, ForeignKey("tenants.id"))