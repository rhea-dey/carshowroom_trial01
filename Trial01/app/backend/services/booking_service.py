from app.backend.repositories.mysql_repository import MySqlRepository

class BookingService:
    '''BookingService handles booking a car for a customer. It checks the car
    exists and then saves the booking through the database repository.'''

    def __init__(self, repository: MySqlRepository):
        '''Saves the database repository so the service can save bookings.'''
        self.repository = repository

    def trigger_booking(
        self,
        customer_id: str,
        car_id: str,
        customizations: dict[str, str] | None = None,
    ) -> str:
        '''Saves a booking and returns its ID, or raises an error if no car.'''
        if self.repository.get_car_detail(car_id) is None:
            raise ValueError("Car not found")
        return self.repository.add_booking(customer_id, car_id, customizations)