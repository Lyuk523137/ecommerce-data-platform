from pathlib import Path

from sqlalchemy import URL, create_engine, event
from sqlalchemy.engine import Engine

DEFAULT_DATABASE_PATH = Path("data/source.db")


def create_source_engine(
    database_path: Path = DEFAULT_DATABASE_PATH,
) -> Engine:
    database_path.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    engine = create_engine(
        URL.create(
            drivername="sqlite",
            database=str(database_path.resolve()),
        ),
        connect_args={
            "timeout": 30,
        },
    )

    @event.listens_for(engine, "connect")
    def enable_foreign_keys(
        dbapi_connection,
        connection_record,
    ) -> None:
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys = ON")
        cursor.close()

    return engine
