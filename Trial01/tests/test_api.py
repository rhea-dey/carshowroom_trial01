from app.backend.backend_service import backendservice
from app.backend.backend_service import CarShowroomBackend
from app.backend.services.auth_service import AuthService
from app.backend.services.customer_info_service import CustomerInfoService

def test_login_function():
    '''Checks that logging in as the sample sales rep works.'''
    payload = backendservice.login("salesrep1", "password123")
    assert payload["success"] is True


def test_catalog_function():
    '''Checks that the catalog lists cars with image bytes and no extra fields.'''
    payload = backendservice.fetch_catalog()
    assert "cars" in payload
    assert len(payload["cars"]) > 0
    assert all(
        car["images"] and isinstance(car["images"][0], bytes)
        for car in payload["cars"]
    )
    assert all(
        "details" not in car and "customImages" not in car
        for car in payload["cars"]
    )
    assert all("specs" not in car for car in payload["cars"])


def test_cardetail_function():
    '''Checks that one car's detail has an id, model, engine and description.'''
    payload = backendservice.fetch_car_detail("CR-101")
    assert payload["carId"] == "CR-101"
    assert "details" not in payload
    assert "model" in payload
    assert "engine" in payload
    assert payload["description"]


def test_booking_function():
    '''Checks that booking a car with customizations returns a booking id.'''
    customizations = {
        "carColour": "Midnight Blue",
        "seatColour": "Tan",
        "tyreSize": "17 Inch",
    }
    booking_payload = backendservice.trigger_booking(
        "CUST-1001",
        "CR-101",
        customizations,
    )
    assert "bookingId" in booking_payload


def test_backend_imports():
    '''Checks that the backend creates its login and customer info services.'''
    backend_instance = CarShowroomBackend()
    assert backend_instance is not None
    assert isinstance(backend_instance.auth_service, AuthService)
    assert isinstance(
        backend_instance.customer_info_service,
        CustomerInfoService,
    )