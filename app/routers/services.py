from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session, joinedload
from typing import List, Optional
from pydantic import BaseModel
import sys
from ..core.database import get_db
from ..models import Service, ServiceCategory
from ..schemas import ServiceOut, ServiceCategoryOut

router = APIRouter(tags=["services"])

@router.get("/__debug_services_router")
def debug_services_router():
    """Endpoint de debug pour vérifier que le bon router services est chargé"""
    return {
        "router": "services",
        "status": "ok",
        "message": "Router services.py actif",
    }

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
    
    # Test endpoint pour vérifier le code
    if category_id == 999:
        return [{"test": "JOINEDLOAD CODE ACTIF", "timestamp": "2025-01-08T20:53:00"}]
    
    query = db.query(Service).options(joinedload(Service.category)).filter(Service.is_active == True)
    
    if category_id:
        query = query.filter(Service.category_id == category_id)
    
    services = query.all()

    # Debug: vérifier les données avant sérialisation
    print(f"DEBUG: Nombre de services trouvés: {len(services)}", file=sys.stderr)
    if services:
        first_service = services[0]
        print(f"DEBUG: Premier service - ID: {first_service.id}, room_type_required: {first_service.room_type_required}", file=sys.stderr)
        print(f"DEBUG: Premier service - category: {first_service.category}", file=sys.stderr)
        if hasattr(first_service, 'category') and first_service.category:
            print(f"DEBUG: Category name: {first_service.category.name}", file=sys.stderr)

    # Sérialisation explicite via Pydantic v2 pour garantir l'inclusion de tous les champs
    serialized = [ServiceOut.model_validate(s, from_attributes=True).model_dump() for s in services]

    return serialized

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


class ServiceUpdate(BaseModel):
    """Schéma pour la mise à jour d'un service"""
    name: Optional[str] = None
    description: Optional[str] = None
    detailed_description: Optional[str] = None
    benefits: Optional[str] = None
    duration_minutes: Optional[int] = None
    category_id: Optional[int] = None
    buffer_before_minutes: Optional[int] = None
    buffer_after_minutes: Optional[int] = None
    target_audience: Optional[str] = None


@router.put("/services/{service_id}", response_model=ServiceOut)
def update_service(
    service_id: int,
    service_update: ServiceUpdate,
    db: Session = Depends(get_db)
):
    """
    Mettre à jour un service (endpoint Admin)
    
    Permet de modifier les informations d'un service existant.
    Seuls les champs fournis seront modifiés.
    """
    # Récupérer le service
    service = db.query(Service).filter(Service.id == service_id).first()
    
    if not service:
        raise HTTPException(status_code=404, detail="Service non trouvé")
    
    # Debug: afficher les données reçues
    print(f"DEBUG: Données reçues pour mise à jour service {service_id}:", file=sys.stderr)
    print(f"  target_audience: {service_update.target_audience}", file=sys.stderr)
    
    # Valider la catégorie si fournie
    if service_update.category_id is not None:
        if service_update.category_id != 0:  # 0 ou None = pas de catégorie
            category = db.query(ServiceCategory).filter(
                ServiceCategory.id == service_update.category_id
            ).first()
            if not category:
                raise HTTPException(status_code=400, detail="Catégorie invalide")
    
    # Valider la durée
    if service_update.duration_minutes is not None:
        if service_update.duration_minutes < 1:
            raise HTTPException(status_code=400, detail="La durée doit être positive")
    
    # Valider les buffers
    if service_update.buffer_before_minutes is not None:
        if service_update.buffer_before_minutes < 0:
            raise HTTPException(status_code=400, detail="Le buffer avant ne peut pas être négatif")
    
    if service_update.buffer_after_minutes is not None:
        if service_update.buffer_after_minutes < 0:
            raise HTTPException(status_code=400, detail="Le buffer après ne peut pas être négatif")
    
    # Mettre à jour uniquement les champs fournis
    update_data = service_update.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(service, field, value)
    
    # Sauvegarder
    db.commit()
    db.refresh(service)
    
    return service
