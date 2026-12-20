import sys
from pathlib import Path

project_root = Path(__file__).resolve().parents[2]
if str(project_root) not in sys.path:
    sys.path.insert(0, str(project_root))

from app.backend.repositories.mysql_repository import MySqlRepository
from app.backend.services.auth_service import AuthService
from app.backend.services.booking_service import BookingService
from app.backend.services.catalog_service import CatalogService
from app.backend.services.customer_info_service import CustomerInfoService

class CarShowroomBackend:
    '''CarShowroomBackend is the single entry point the screens use to talk to
    the backend. It creates the database repository and passes it to the login,
    catalog, booking and customer info services.'''

    def __init__(self, repository: MySqlRepository | None = None):
        '''Saves the repository (or makes one) and builds each service.'''
        self.repository = (
            repository if repository is not None else MySqlRepository()
        )
        self.auth_service = AuthService(self.repository)
        self.catalog_service = CatalogService(self.repository)
        self.booking_service = BookingService(self.repository)
        self.customer_info_service = CustomerInfoService(self.repository)

    def login(self, username: str, password: str) -> dict[str, bool | str]:
        '''Passes the username and password to the auth service to log in.'''
        return self.auth_service.login(username, password)

    def add_customer_info(
        self,
        first_name: str,
        last_name: str,
        email_id: str,
        phone_number: str,
    ) -> tuple[dict[str, str | int], bool]:
        '''Asks the customer info service to save a new customer's details.'''
        return self.customer_info_service.add_customer_info(
            first_name,
            last_name,
            email_id,
            phone_number,
        )

    def update_customer_info(
        self,
        customer_info_id: int,
        first_name: str,
        last_name: str,
        email_id: str,
        phone_number: str,
    ) -> tuple[dict[str, str | int], bool]:
        '''Asks the customer info service to change a customer's details.'''
        return self.customer_info_service.update_customer_info(
            customer_info_id,
            first_name,
            last_name,
            email_id,
            phone_number,
        )

    def fetch_catalog(self) -> dict[str, list[dict[str, object]]]:
        '''Returns all cars in a dictionary under the key "cars".'''
        return {"cars": self.catalog_service.get_catalog()}

    def fetch_car_detail(self, car_id: str) -> dict[str, object]:
        '''Returns the full details of one car from the catalog service.'''
        return self.catalog_service.get_car_detail(car_id)

    def trigger_booking(
        self,
        customer_id: str,
        car_id: str,
        customizations: dict[str, str] | None = None,
    ) -> dict[str, str]:
        '''Books a car with the booking service and returns the bookingId.'''
        booking_id = self.booking_service.trigger_booking(
            customer_id,
            car_id,
            customizations,
        )
        return {"bookingId": booking_id}

backendservice = CarShowroomBackend()