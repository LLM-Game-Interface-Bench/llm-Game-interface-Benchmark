from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from typing import List

from config.database import get_db
from services.turn_service import TurnService
from schemas.turn import Turn, TurnCreate

router = APIRouter(prefix="/turns", tags=["turns"])

@router.post("/", response_model=Turn)
def create_turn(turn: TurnCreate, db: Session = Depends(get_db)):
    turn_service = TurnService(db)
    return turn_service.create_turn(turn)

@router.get("/", response_model=List[Turn])
def read_turns(skip: int = 0, limit: int = 100, db: Session = Depends(get_db)):
    turn_service = TurnService(db)
    return turn_service.get_turns(skip, limit)

@router.get("/{turn_id}", response_model=Turn)
def read_turn(turn_id: int, db: Session = Depends(get_db)):
    turn_service = TurnService(db)
    return turn_service.get_turn_by_id(turn_id)