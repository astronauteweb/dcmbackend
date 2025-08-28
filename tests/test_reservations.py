from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

def test_create_and_read_reservation():
    data = {
        "name": "Test User",
        "email": "test@example.com",
        "service": "Massage bébé",
        "date": "2025-06-03T10:00:00",
        "notes": "Aucune allergie"
    }
    response = client.post("/reservations/", json=data)
    assert response.status_code == 200
    res = response.json()
    assert res["name"] == data["name"]
    assert res["email"] == data["email"]
    assert res["service"] == data["service"]
    assert res["notes"] == data["notes"]

    # Lecture de la réservation créée
    reservation_id = res["id"]
    response = client.get(f"/reservations/{reservation_id}")
    assert response.status_code == 200
    res2 = response.json()
    assert res2["id"] == reservation_id
