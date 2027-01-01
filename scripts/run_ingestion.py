import argparse
from datetime import timedelta

import httpx

from ecommerce_data_platform.config import get_settings
from ecommerce_data_platform.connectors.postgres import get_engine
from ecommerce_data_platform.ingestion.entities import ENTITIES
from ecommerce_data_platform.ingestion.loader import RawLoader
from ecommerce_data_platform.ingestion.pipeline import ingest_incremental


def main() -> None:

    parser = argparse.ArgumentParser(
        description="Run the e-commerce ingestion pipeline."
    )

    parser.add_argument(
        "--entity",
        choices=["all", *ENTITIES.keys()],
        default="all",
    )

    parser.add_argument(
        "--page-size",
        type=int,
        default=100,
        choices=range(1, 501),
        metavar="1-500",
    )

    parser.add_argument(
        "--full",
        action="store_true",
        help="Ignore the existing watermark and extract all records.",
    )

    parser.add_argument(
        "--lookback-minutes",
        type=int,
        default=5,
        help="Overlap between incremental extraction windows.",
    )

    parser.add_argument(
        "--fail-on-rejected",
        action="store_true",
        help="Exit with an error if any records are rejected.",
    )

    args = parser.parse_args()

    settings = get_settings()
    engine = get_engine()
    loader = RawLoader()

    entities = (
        list(ENTITIES.values()) if args.entity == "all" else [ENTITIES[args.entity]]
    )

    results = []

    with httpx.Client(
        base_url=settings.source_api_url,
        timeout=30.0,
    ) as client:
        for entity in entities:
            result = ingest_incremental(
                client,
                engine,
                loader,
                entity,
                page_size=args.page_size,
                full=args.full,
                lookback=timedelta(minutes=args.lookback_minutes),
            )

            results.append(result)

    print("\n" + "=" * 70)
    print("INGESTION SUMMARY")
    print("=" * 70)

    for result in results:
        print(
            f"{result.entity:15} "
            f"extracted={result.extracted:5} "
            f"loaded={result.loaded:5} "
            f"skipped={result.skipped:5} "
            f"rejected={result.rejected:5}"
        )

    print("-" * 70)

    print(
        f"{'TOTAL':15} "
        f"extracted={sum(r.extracted for r in results):5} "
        f"loaded={sum(r.loaded for r in results):5} "
        f"skipped={sum(r.skipped for r in results):5} "
        f"rejected={sum(r.rejected for r in results):5}"
    )
    if args.fail_on_rejected and any(result.rejected > 0 for result in results):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
