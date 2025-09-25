from sqlalchemy.orm import Session
from fastapi import HTTPException
from entities.turn import Turn
from schemas.turn import TurnCreate

class TurnService:
    def __init__(self, db: Session):
        self.db = db
    
    def create_turn(self, turn: TurnCreate):
        db_turn = Turn(**turn.model_dump())
        self.db.add(db_turn)
        self.db.commit()
        self.db.refresh(db_turn)
        return db_turn
    
    def get_turns(self, skip: int = 0, limit: int = 100):
        return self.db.query(Turn).offset(skip).limit(limit).all()
    
    def get_turn_by_id(self, turn_id: int):
        db_turn = self.db.query(Turn).filter(Turn.id == turn_id).first()
        if not db_turn:
            raise HTTPException(status_code=404, detail="Turn not found")
        return db_turn