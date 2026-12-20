from app.backend.repositories.mysql_repository import MySqlRepository

class CatalogService:
    '''CatalogService provides the list of cars and the details of each car. It
    reads the car data from the database repository.'''

    def __init__(self, repository: MySqlRepository):
        '''Saves the database repository so the service can read car data.'''
        self.repository = repository

    def get_catalog(self) -> list[dict[str, object]]:
        '''Returns the list of all cars in the showroom.'''
        cars = self.repository.get_catalog()
        return cars

    def get_car_detail(self, car_id: str) -> dict[str, object]:
        '''Returns the details of one car, or raises an error if not found.'''
        car = self.repository.get_car_detail(car_id)
        if car is None:
            raise ValueError(f"Car {car_id} not found")
        return car