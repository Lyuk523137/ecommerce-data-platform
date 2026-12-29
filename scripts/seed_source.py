import argparse
import json

from ecommerce_data_platform.source_api.database import (
    create_source_engine,
)
from ecommerce_data_platform.source_api.generator import (
    SeedConfig,
    seed_database,
)


def main() -> None:

    parser = argparse.ArgumentParser(description="Generate synthetic e-commerce data.")

    parser.add_argument(
        "--customers",
        type=int,
        default=100,
    )

    parser.add_argument(
        "--products",
        type=int,
        default=50,
    )

    parser.add_argument(
        "--orders",
        type=int,
        default=1000,
    )

    parser.add_argument(
        "--seed",
        type=int,
        default=42,
    )

    parser.add_argument(
        "--batch-size",
        type=int,
        default=1000,
    )

    parser.add_argument(
        "--reset",
        action="store_true",
        help="Replace existing synthetic source data.",
    )

    args = parser.parse_args()

    config = SeedConfig(
        customers=args.customers,
        products=args.products,
        orders=args.orders,
        seed=args.seed,
        batch_size=args.batch_size,
    )

    engine = create_source_engine()

    try:
        result = seed_database(
            engine,
            config,
            reset=args.reset,
        )

        print("Source database generated successfully!")
        print(json.dumps(result, indent=2))
        print(f"Total records: {sum(result.values()):,}")

    except ValueError as error:
        print(f"Error: {error}")
        raise SystemExit(1)

    finally:
        engine.dispose()


if __name__ == "__main__":
    main()
