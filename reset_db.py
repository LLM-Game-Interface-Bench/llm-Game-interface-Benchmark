#!/usr/bin/env python3
"""
DB 테이블 초기화 스크립트
"""
import os
import sys
sys.path.append('api-server')

from api_server.common.database import engine
from api_server.common.entities import Base

def reset_database():
    """모든 테이블 삭제 후 재생성"""
    print("🗑️  모든 테이블 삭제 중...")
    Base.metadata.drop_all(bind=engine)
    
    print("🔨 테이블 재생성 중...")
    Base.metadata.create_all(bind=engine)
    
    print("✅ DB 초기화 완료!")

if __name__ == "__main__":
    reset_database()