from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, DeclarativeBase

import os
from dotenv import load_dotenv

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL")

engine = create_engine(DATABASE_URL, echo=True, pool_pre_ping=True)

class Base(DeclarativeBase):
    pass

SessionLocal = sessionmaker(
    autoflush=False,
    bind=engine,
)

def get_db():
    print("db 연결 시작")
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
        print("db 종료")