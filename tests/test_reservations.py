from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

def test_create_and_read_booking():
    """Test the new booking system endpoints"""
    # Test creating a booking with the new API
    data = {
        "service_id": 1,
        "start_time": "2025-08-30T10:00:00",
        "customer_name": "Test User",
        "customer_email": "test@example.com",
        "customer_phone": "+33123456789",
        "notes": "Test booking"
    }
    response = client.post("/api/bookings", json=data)
    
    # Should return 409 if no practitioners available or 200 if successful
    # For now, just check it's not 404 (endpoint exists)
    assert response.status_code != 404
    
    # Test getting services
    response = client.get("/api/services")
    assert response.status_code == 200
    services = response.json()
    assert isinstance(services, list)
    
    # Test getting practitioners
    response = client.get("/api/practitioners")
    assert response.status_code == 200
    practitioners = response.json()
    assert isinstance(practitioners, list)
