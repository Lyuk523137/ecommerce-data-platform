import json

from sqlalchemy.exc import SQLAlchemyError

from ecommerce_data_platform.connectors.postgres import (
    check_connection,
)


def main() -> None:
    try:
        database_info = check_connection()

        print("Database connection successful")
        print(json.dumps(database_info, indent=2))

    except SQLAlchemyError as error:
        print(
            "Database connection failed:",
            type(error).__name__,
        )
        raise SystemExit(1)


if __name__ == "__main__":
    main()
