from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List
from ..core.database import get_db
from ..models import Service, ServiceCategory
from ..schemas import ServiceOut, ServiceCategoryOut

router = APIRouter(prefix="/api", tags=["services"])

@router.get("/categories", response_model=List[ServiceCategoryOut])
def get_service_categories(db: Session = Depends(get_db)):
    """Récupérer toutes les catégories de services actives"""
    categories = db.query(ServiceCategory).filter(
        ServiceCategory.is_active == True
    ).order_by(ServiceCategory.display_order).all()
    return categories

@router.get("/services", response_model=List[ServiceOut])
def get_services(category_id: int = None, db: Session = Depends(get_db)):
    """Récupérer tous les services actifs, optionnellement filtrés par catégorie"""
    query = db.query(Service).filter(Service.is_active == True)
    
    if category_id:
        query = query.filter(Service.category_id == category_id)
    
    services = query.all()
    return services

@router.get("/services/{service_id}", response_model=ServiceOut)
def get_service(service_id: int, db: Session = Depends(get_db)):
    """Récupérer un service spécifique"""
    service = db.query(Service).filter(
        Service.id == service_id,
        Service.is_active == True
    ).first()
    
    if not service:
        raise HTTPException(status_code=404, detail="Service not found")
    
    return service

@router.get("/categories/{category_slug}/services", response_model=List[ServiceOut])
def get_services_by_category_slug(category_slug: str, db: Session = Depends(get_db)):
    """Récupérer tous les services d'une catégorie par son slug"""
    category = db.query(ServiceCategory).filter(
        ServiceCategory.slug == category_slug,
        ServiceCategory.is_active == True
    ).first()
    
    if not category:
        raise HTTPException(status_code=404, detail="Category not found")
    
    services = db.query(Service).filter(
        Service.category_id == category.id,
        Service.is_active == True
    ).all()
    
    return services
