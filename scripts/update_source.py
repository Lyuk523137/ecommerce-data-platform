import argparse
from datetime import UTC, datetime

from sqlalchemy import select, update

from ecommerce_data_platform.source_api.database import (
    create_source_engine,
)
from ecommerce_data_platform.source_api.models import Customer


def main() -> None:

    parser = argparse.ArgumentParser(
        description="Simulate a customer update in SQLite."
    )

    parser.add_argument(
        "--customer-id",
        type=int,
        default=1,
    )

    args = parser.parse_args()

    engine = create_source_engine()
    table = Customer.__table__

    try:
        with engine.begin() as connection:
            customer = (
                connection.execute(
                    select(table).where(table.c.customer_id == args.customer_id)
                )
                .mappings()
                .one_or_none()
            )

            if customer is None:
                raise ValueError("Customer not found.")

            old_country = customer["country"]

            new_country = "AT" if old_country == "DE" else "DE"

            timestamp = datetime.now(UTC).replace(tzinfo=None)

            if timestamp <= customer["updated_at"]:
                raise ValueError("New timestamp must be newer than the existing one.")

            connection.execute(
                update(table)
                .where(table.c.customer_id == args.customer_id)
                .values(
                    country=new_country,
                    updated_at=timestamp,
                )
            )

        print(f"Customer {args.customer_id} updated")
        print(f"Country: {old_country} -> {new_country}")
        print(f"Updated at: {timestamp.isoformat()}Z")

    finally:
        engine.dispose()


if __name__ == "__main__":
    main()
