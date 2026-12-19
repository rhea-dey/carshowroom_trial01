from __future__ import annotations

from app.backend.repositories.mysql_repository import MySqlRepository

class BookingService:
    def __init__(self, repository: MySqlRepository):
        self.repository = repository

    def trigger_booking(
        self,
        customer_id: str,
        car_id: str,
        customizations: dict[str, str] | None = None,
    ) -> str:
        if self.repository.get_car_detail(car_id) is None:
            raise ValueError("Car not found")
        return self.repository.add_booking(customer_id, car_id, customizations)