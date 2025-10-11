from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker
import os
from dotenv import load_dotenv

load_dotenv()

def get_database_url():
    """환경에 따른 DB URL 반환"""
    if os.getenv("AZURE_ENV"):  # Azure 환경
        return (
            f"postgresql://{os.getenv('AZURE_DB_USER')}:"
            f"{os.getenv('AZURE_DB_PASSWORD')}@"
            f"{os.getenv('AZURE_DB_HOST')}:"
            f"{os.getenv('AZURE_DB_PORT', 5432)}/"
            f"{os.getenv('AZURE_DB_NAME')}?sslmode=require"
        )
    else:  # 로컬 환경
        return os.getenv("DATABASE_URL")

DATABASE_URL = get_database_url()

# SSL 설정 포함 엔진 생성
engine = create_engine(
    DATABASE_URL,
    connect_args={"sslmode": "require"} if "azure" in DATABASE_URL.lower() else {}
)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()