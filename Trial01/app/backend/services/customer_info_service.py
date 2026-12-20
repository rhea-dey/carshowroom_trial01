from app.backend.repositories.mysql_repository import MySqlRepository

class CustomerInfoService:
    '''CustomerInfoService adds and changes customer details. It hands the
    work to the database repository, which saves the details.'''

    def __init__(self, repository: MySqlRepository):
        '''Saves the database repository so the service can save customers.'''
        self.repository = repository

    def add_customer_info(
        self,
        first_name: str,
        last_name: str,
        email_id: str,
        phone_number: str,
    ) -> tuple[dict[str, str | int], bool]:
        '''Saves a new customer and returns the record and if it existed.'''
        return self.repository.add_customer_info(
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
        '''Changes a customer and returns the record and if it clashed.'''
        return self.repository.update_customer_info(
            customer_info_id,
            first_name,
            last_name,
            email_id,
            phone_number,
        )