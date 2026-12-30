from fastapi.testclient import TestClient
from app.main import app

client = TestClient( app )

def test_health():
    response = client.get( "/health" )

    assert response.status_code == 200
    assert response.json() == { "status": "ok" }

def test_predict():
    payload = {
        "year" : 2015,
        "miles" : 50000,
        "make" : "Toyota",
        "model" : "Camry"
    }
    response = client.post( "/predict", json=payload )
    data = response.json()

    assert response.status_code == 200
    assert "predicted_price" in data

    assert isinstance( data[ "predicted_price" ], float )
    assert data[ "predicted_price" ] > 0


def test_predict_repaired_model_names():
    # The pipeline puts back digits the scraper removed, so these now resolve.
    # Before, "BMW X3" was stored as "X" and "Grand Cherokee" as "Grand".
    cars = [ ( "BMW", "X3" ), ( "Jeep", "Grand Cherokee" ), ( "Toyota", "RAV4" ), ( "Land Rover", "LR4" ) ]

    for make, model in cars:
        payload = { "year" : 2016, "miles" : 60000, "make" : make, "model" : model }
        response = client.post( "/predict", json=payload )

        assert response.status_code == 200, f"{make} {model}: {response.text}"
        assert response.json()[ "predicted_price" ] > 0

def test_predict_unknown_model():
    payload = { "year" : 2016, "miles" : 60000, "make" : "Toyota", "model" : "Not A Car" }

    assert client.post( "/predict", json=payload ).status_code == 400
