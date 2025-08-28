from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List
from app import schemas, crud, models
from app.db import SessionLocal, engine

models.Base.metadata.create_all(bind=engine)

router = APIRouter()

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

@router.post("/", response_model=schemas.ReservationOut)
def create_reservation(reservation: schemas.ReservationCreate, db: Session = Depends(get_db)):
    return crud.create_reservation(db, reservation)

@router.get("/", response_model=List[schemas.ReservationOut])
def read_reservations(skip: int = 0, limit: int = 100, db: Session = Depends(get_db)):
    return crud.get_reservations(db, skip=skip, limit=limit)

@router.get("/{reservation_id}", response_model=schemas.ReservationOut)
def read_reservation(reservation_id: int, db: Session = Depends(get_db)):
    db_res = crud.get_reservation(db, reservation_id)
    if db_res is None:
        raise HTTPException(status_code=404, detail="Reservation not found")
    return db_res

@router.put("/{reservation_id}", response_model=schemas.ReservationOut)
def update_reservation(reservation_id: int, reservation: schemas.ReservationUpdate, db: Session = Depends(get_db)):
    db_res = crud.update_reservation(db, reservation_id, reservation)
    if db_res is None:
        raise HTTPException(status_code=404, detail="Reservation not found")
    return db_res

@router.delete("/{reservation_id}", response_model=schemas.ReservationOut)
def delete_reservation(reservation_id: int, db: Session = Depends(get_db)):
    db_res = crud.delete_reservation(db, reservation_id)
    if db_res is None:
        raise HTTPException(status_code=404, detail="Reservation not found")
    return db_res
