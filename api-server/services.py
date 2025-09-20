from sqlalchemy.orm import Session
from fastapi import HTTPException
import models
import schemas

class UserService:
    def __init__(self, db: Session):
        self.db = db
    
    def create_user(self, user: schemas.UserCreate):
        # 이메일 중복 체크
        db_user = self.db.query(models.User).filter(models.User.email == user.email).first()
        if db_user:
            raise HTTPException(status_code=400, detail="Email already registered")
        
        # 사용자 생성
        db_user = models.User(name=user.name, email=user.email)
        self.db.add(db_user)
        self.db.commit()
        self.db.refresh(db_user)
        return db_user
    
    def get_users(self, skip: int = 0, limit: int = 100):
        return self.db.query(models.User).offset(skip).limit(limit).all()
    
    def get_user_by_id(self, user_id: int):
        db_user = self.db.query(models.User).filter(models.User.id == user_id).first()
        if not db_user:
            raise HTTPException(status_code=404, detail="User not found")
        return db_user