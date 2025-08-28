from sqlalchemy.orm import Session
from app import models, schemas

def get_reservation(db: Session, reservation_id: int):
    return db.query(models.Reservation).filter(models.Reservation.id == reservation_id).first()

def get_reservations(db: Session, skip: int = 0, limit: int = 100):
    return db.query(models.Reservation).offset(skip).limit(limit).all()

def create_reservation(db: Session, reservation: schemas.ReservationCreate):
    db_res = models.Reservation(**reservation.dict())
    db.add(db_res)
    db.commit()
    db.refresh(db_res)
    return db_res

def update_reservation(db: Session, reservation_id: int, reservation: schemas.ReservationUpdate):
    db_res = get_reservation(db, reservation_id)
    if db_res:
        for field, value in reservation.dict().items():
            setattr(db_res, field, value)
        db.commit()
        db.refresh(db_res)
    return db_res

def delete_reservation(db: Session, reservation_id: int):
    db_res = get_reservation(db, reservation_id)
    if db_res:
        db.delete(db_res)
        db.commit()
    return db_res
