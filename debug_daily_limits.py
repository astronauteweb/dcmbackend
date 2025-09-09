#!/usr/bin/env python3
"""Debug direct du service daily limits"""

from datetime import date
from app.core.database import SessionLocal
from app.services.daily_limits_service import DailyLimitsService

def debug_daily_limits():
    db = SessionLocal()
    service = DailyLimitsService(db)
    
    today = date.today()
    print(f"=== Debug Daily Limits pour {today} ===")
    
    try:
        # Test des méthodes individuelles
        print("1. Test spa_baby_count...")
        spa_count = service.get_spa_baby_daily_count(today)
        print(f"   Spa baby count: {spa_count}")
        
        print("2. Test massage_count...")
        massage_count = service.get_massage_daily_count(today)
        print(f"   Massage count: {massage_count}")
        
        print("3. Test massage_distribution...")
        distribution = service.get_massage_distribution_by_practitioner(today)
        print(f"   Distribution: {distribution}")
        
        print("4. Test get_daily_limits_summary...")
        summary = service.get_daily_limits_summary(today)
        print(f"   Summary: {summary}")
        
    except Exception as e:
        print(f"❌ Erreur: {e}")
        import traceback
        traceback.print_exc()
    
    finally:
        db.close()

if __name__ == "__main__":
    debug_daily_limits()
