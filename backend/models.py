from sqlalchemy.orm import declarative_base
from sqlalchemy import Column, Integer, String, Text, Boolean, BigInteger

Base = declarative_base()

class User(Base):
    __tablename__ = "users"
    user_id = Column(String, primary_key=True)
    phone = Column(String, nullable=False)
    created_at = Column(BigInteger, nullable=False)

class Log(Base):
    __tablename__ = "logs"
    id = Column(Integer, primary_key=True, autoincrement=True)
    ts = Column(String, nullable=False)
    level = Column(String, nullable=False)
    category = Column(String, nullable=False)
    message = Column(Text, nullable=False)
    session_id = Column(String, nullable=False)
    user_id = Column(String, nullable=False)
    data = Column(Text, nullable=False)

class Transaction(Base):
    __tablename__ = "transactions"
    id = Column(Integer, primary_key=True, autoincrement=True)
    txn_id = Column(String, nullable=False)
    user_id = Column(String, nullable=False)
    txn_type = Column(String, nullable=False)
    success = Column(Boolean, nullable=False)
    amount = Column(Integer, nullable=False, default=0)
    started_at = Column(BigInteger, nullable=False)
    duration_ms = Column(Integer, nullable=False)



