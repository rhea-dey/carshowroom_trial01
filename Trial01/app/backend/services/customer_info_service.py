from app.backend.repositories.mysql_repository import MySqlRepository

class CustomerInfoService:
    def __init__(self, repository: MySqlRepository):
        self.repository = repository

    def add_customer_info(
        self,
        first_name: str,
        last_name: str,
        email_id: str,
        phone_number: str,
    ) -> tuple[dict[str, str | int], bool]:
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
        return self.repository.update_customer_info(
            customer_info_id,
            first_name,
            last_name,
            email_id,
            phone_number,
        )