"""
Router pour la gestion des limites quotidiennes
"""

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from pydantic import BaseModel
from datetime import date
from typing import Dict, Optional

from app.core.database import get_db
from app.services.daily_limits_service import DailyLimitsService


router = APIRouter(prefix="/api/daily-limits", tags=["daily-limits"])


class DailyLimitCheck(BaseModel):
    service_type: str
    current_count: int
    daily_limit: Optional[int]
    can_book: bool
    remaining_slots: Optional[int]
    distribution_by_practitioner: Optional[Dict[int, int]] = None
    preferred_practitioner_id: Optional[int] = None


class DailyLimitsSummary(BaseModel):
    date: str
    spa_baby: Dict
    massage: Dict


@router.get("/check/{service_name}")
def check_service_daily_limit(
    service_name: str,
    target_date: date = Query(..., description="Date à vérifier (YYYY-MM-DD)"),
    db: Session = Depends(get_db)
):
    """
    Vérifie les limites quotidiennes pour un service donné
    """
    daily_limits_service = DailyLimitsService(db)
    result = daily_limits_service.check_service_daily_limit(service_name, target_date)
    
    return DailyLimitCheck(**result)


@router.get("/summary")
def get_daily_limits_summary(
    target_date: date = Query(..., description="Date à analyser (YYYY-MM-DD)"),
    db: Session = Depends(get_db)
):
    """
    Retourne un résumé complet des limites quotidiennes pour une date donnée
    """
    daily_limits_service = DailyLimitsService(db)
    summary = daily_limits_service.get_daily_limits_summary(target_date)
    
    return DailyLimitsSummary(**summary)


@router.get("/spa-baby/count")
def get_spa_baby_daily_count(
    target_date: date = Query(..., description="Date à vérifier (YYYY-MM-DD)"),
    db: Session = Depends(get_db)
):
    """
    Compte le nombre de spa bébé réservés pour une date donnée
    """
    daily_limits_service = DailyLimitsService(db)
    count = daily_limits_service.get_spa_baby_daily_count(target_date)
    
    return {
        "date": target_date.isoformat(),
        "service_type": "spa_baby",
        "current_count": count,
        "daily_limit": daily_limits_service.SPA_BABY_DAILY_LIMIT,
        "can_book": count < daily_limits_service.SPA_BABY_DAILY_LIMIT,
        "remaining_slots": max(0, daily_limits_service.SPA_BABY_DAILY_LIMIT - count)
    }


@router.get("/massage/count")
def get_massage_daily_count(
    target_date: date = Query(..., description="Date à vérifier (YYYY-MM-DD)"),
    db: Session = Depends(get_db)
):
    """
    Compte le nombre de massages réservés pour une date donnée
    """
    daily_limits_service = DailyLimitsService(db)
    count = daily_limits_service.get_massage_daily_count(target_date)
    
    return {
        "date": target_date.isoformat(),
        "service_type": "massage",
        "current_count": count,
        "daily_limit": daily_limits_service.MASSAGE_DAILY_LIMIT,
        "can_book": count < daily_limits_service.MASSAGE_DAILY_LIMIT,
        "remaining_slots": max(0, daily_limits_service.MASSAGE_DAILY_LIMIT - count)
    }


@router.get("/massage/distribution")
def get_massage_distribution(
    target_date: date = Query(..., description="Date à analyser (YYYY-MM-DD)"),
    db: Session = Depends(get_db)
):
    """
    Retourne la répartition des massages par praticien pour une date donnée
    """
    daily_limits_service = DailyLimitsService(db)
    distribution = daily_limits_service.get_massage_distribution_by_practitioner(target_date)
    preferred_practitioner = daily_limits_service.get_preferred_practitioner_for_massage(target_date)
    
    return {
        "date": target_date.isoformat(),
        "distribution_by_practitioner": distribution,
        "preferred_practitioner_id": preferred_practitioner,
        "total_massages": sum(distribution.values()),
        "daily_limit": daily_limits_service.MASSAGE_DAILY_LIMIT,
        "can_book_more": sum(distribution.values()) < daily_limits_service.MASSAGE_DAILY_LIMIT
    }


@router.get("/massage/preferred-practitioner")
def get_preferred_practitioner_for_massage(
    target_date: date = Query(..., description="Date pour laquelle réserver"),
    db: Session = Depends(get_db)
):
    """
    Retourne le praticien préféré pour un nouveau massage
    """
    daily_limits_service = DailyLimitsService(db)
    preferred_practitioner_id = daily_limits_service.get_preferred_practitioner_for_massage(target_date)
    
    if preferred_practitioner_id is None:
        raise HTTPException(
            status_code=400, 
            detail="Aucun praticien disponible - limite quotidienne atteinte"
        )
    
    return {
        "date": target_date.isoformat(),
        "preferred_practitioner_id": preferred_practitioner_id,
        "reason": "Praticien avec le moins de massages pour cette date"
    }


@router.get("/limits-config")
def get_limits_configuration():
    """
    Retourne la configuration des limites quotidiennes
    """
    return {
        "spa_baby": {
            "daily_limit": DailyLimitsService.SPA_BABY_DAILY_LIMIT,
            "services": DailyLimitsService.SPA_BABY_SERVICES
        },
        "massage": {
            "daily_limit": DailyLimitsService.MASSAGE_DAILY_LIMIT,
            "individual_limit_per_practitioner": 2,
            "services": DailyLimitsService.MASSAGE_SERVICES
        }
    }
