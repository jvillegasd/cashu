import argparse
import json
import os
import uuid
from collections.abc import Generator
from datetime import datetime, timedelta
from random import choice, randint
from typing import Any, TypedDict

from faker import Faker
from logs.logger import get_logger
from sqlalchemy import (
    UUID,
    Boolean,
    Column,
    CursorResult,
    DateTime,
    Float,
    Integer,
    Interval,
    String,
    create_engine,
    insert,
    select,
    text,
)
from src.auth.security import hash_password
from src.models import Base
from src.settings import settings

DATABASE_URL = str(settings.DATABASE_URL)

# Form sync Database URL
db_driver = settings.DATABASE_URL.scheme
db_driver_parts = db_driver.split("+")
if len(db_driver_parts) > 1:  # e.g. postgresql+asyncpg
    sync_scheme = db_driver_parts[0].strip()
    DATABASE_URL = DATABASE_URL.replace(  # replace with sync driver
        db_driver, sync_scheme
    )

logger = get_logger(__name__)


class TableImportData(TypedDict):
    table_path: str
    table_variable_name: str


class DataTypeMapper(TypedDict):
    type_: Integer | Float | Boolean | String | UUID | DateTime | Interval
    fake_type: int | float | bool | str | timedelta | datetime


class DataSeeder:
    """This class is used to seed the database with data.

    ...

    Attributes
    ----------
    seeds_path: str, optional
        Absolute path to `seeds` folder (default None)

    number_of_records: int, optional
        Number of records to generate with fake data (default 10)

    exclude_list: list, optional
        List of tables to exclude of generating fake data or loading seeds (default None)
    """

    def __init__(
        self,
        seeds_path: str | None = None,
        number_of_records: int = 10,
        exclude_list: list | None = None,
        silent_error: bool = False,
    ):
        self.seeds_path = seeds_path
        self.number_of_records = number_of_records
        self.exclude_list = exclude_list or []
        self.silent_error = silent_error

        self.fake = Faker()
        self.engine = create_engine(DATABASE_URL)

        # Create a new metadata object and loads all tables from database
        self.local_metadata = Base.metadata
        self.local_metadata.reflect(bind=self.engine)

        # Exclude alembic table
        self.exclude_list.append("alembic_version")

    def save_record(self, table_name: str, row_data: dict) -> bool:
        """Save a record to the database.

        Parameters
        ----------
        table_name: str
            The name of the table to save the data to.

        row_data: dict
            The data to save to the database.

        Returns
        -------
        bool:
            True if the record was saved successfully, False otherwise.
        """

        try:
            table = self.local_metadata.tables[table_name]
            with self.engine.begin() as conn:
                conn.execute(insert(table), row_data)
                logger.debug(f"Record saved to '{table_name}' table.")
                return True
        except Exception as e:
            if not self.silent_error:
                logger.error(f"Error saving record to '{table_name}': {e}")
                raise
            logger.warning(f"Error saving record to '{table_name}': {e}")
            return False

    def get_table_column_data(self, table_name: str, column_name: str) -> list[dict]:
        """Get all data from a specific column in a table.

        Parameters
        ----------
        table_name: str
            The name of the table to query.

        column_name: str
            The name of the column to get data from.

        Returns
        -------
        list[dict]:
            A list of dictionaries containing the column data.
        """

        try:
            table = self.local_metadata.tables[table_name]
            with self.engine.begin() as conn:
                cursor: CursorResult = conn.execute(select(table.c[column_name]))
                return [row._asdict() for row in cursor.all()]
        except Exception as e:
            logger.error(f"Error getting column data from '{table_name}': {e}")
            return []

    def generate_fake_row_data(self, table_name: str) -> dict:
        """Generate fake data for a table row.

        Parameters
        ----------
        table_name: str
            The name of the table to generate data for.

        Returns
        -------
        dict:
            A dictionary containing fake data for the table row.
        """

        table = self.local_metadata.tables[table_name]
        row_data = {}

        for column in table.columns:
            if column.primary_key:
                row_data[column.name] = self._generate_fake_primary_key(column)
            elif column.foreign_keys:
                row_data[column.name] = self._generate_fake_relationship(column)
            else:
                row_data[column.name] = self._generate_fake_column_data(column)

        return row_data

    def _generate_fake_primary_key(self, column: Column) -> str | int:
        """Generate a fake primary key value."""

        if isinstance(column.type, UUID):
            return str(uuid.uuid4())
        elif isinstance(column.type, Integer):
            return randint(1, 1000000)  # nosec: B311
        else:
            return str(uuid.uuid4())

    def _generate_fake_relationship(self, column: Column) -> str | int:
        """Generate a fake foreign key value."""

        # Get existing values from the referenced table
        referenced_table = list(column.foreign_keys)[0].column.table
        existing_values = self.get_table_column_data(
            referenced_table.name, referenced_table.primary_key.columns[0].name
        )

        if existing_values:
            return choice(existing_values)[referenced_table.primary_key.columns[0].name]  # nosec: B311
        else:
            # If no existing values, generate a new one
            return self._generate_fake_primary_key(column)

    def _get_data_types_mapper(self) -> list[DataTypeMapper]:
        """Get a list of data type mappers for fake data generation."""

        return [
            {"type_": Integer, "fake_type": randint(1, 100)},  # nosec: B311
            {"type_": Float, "fake_type": self.fake.pyfloat()},
            {"type_": Boolean, "fake_type": self.fake.boolean()},
            {"type_": String, "fake_type": self.fake.word()},
            {"type_": UUID, "fake_type": str(uuid.uuid4())},
            {"type_": DateTime, "fake_type": self.fake.date_time()},
            {"type_": Interval, "fake_type": timedelta(days=randint(1, 365))},  # nosec: B311
        ]

    def _generate_fake_column_data(self, column: Column) -> Any:
        """Generate fake data for a column based on its type."""

        for data_type in self._get_data_types_mapper():
            if isinstance(column.type, data_type["type_"]):
                logger.debug("Found data type")
                return data_type["fake_type"]

        return None

    def get_tables_from_registry(self) -> Generator[str]:
        """Loads all tables from global registry `Base.metadata` located in
        `src.models`. During the iteration of tables, they are validated by
        checking if they appear in `self.local_metadata` registry. This local
        metadata is created at instantiation and reflect database.

        Returns
        -------
        Generator[str]:
            Generator of database table names.
        """

        for table in sorted(
            self.local_metadata.sorted_tables, key=lambda t: t.name, reverse=True
        ):
            table_not_in_database: bool = table.name not in self.local_metadata.tables
            if table_not_in_database or table.name in self.exclude_list:
                logger.info(
                    f"Table '{table.name}' not found inside database reflect or excluded from seeding."
                )
                continue

            yield table.name

    def generate(self):
        """For each table in the registry, generate a number
        of fake records equal to the number of records specified by
        the user, and save them to the database.
        """

        logger.info("Starting to seed database generating random values.")
        for table_name in self.get_tables_from_registry():
            for _ in range(self.number_of_records):
                row_data = self.generate_fake_row_data(table_name)
                self.save_record(table_name, row_data)
            logger.info(
                f"{self.number_of_records} records in '{table_name}' added to db"
            )

    def load_json_files(self) -> dict[str, list]:
        """Load JSON files from the seeds_path directory and its subdirectories.

        Returns
        -------
        dict[str, list]:
            A list of dictionaries representing the content of each JSON file.
        """

        json_data: dict[str, list] = {}
        if not self.seeds_path or not os.path.exists(self.seeds_path):
            return json_data

        for root, _, files in os.walk(self.seeds_path):
            for filename in files:
                if filename.endswith(".json"):
                    file_path = os.path.join(root, filename)
                    with open(file_path, "r", encoding="utf-8") as file:
                        table_seed = json.load(file)
                        if table_seed["table_name"] not in json_data:
                            json_data[table_seed["table_name"]] = []
                        json_data[table_seed["table_name"]].extend(table_seed["rows"])
        return json_data

    def seed_from_json(self):
        """Seed the database with data from JSON files located in the seeds_path."""

        seeds: dict[str, list] = self.load_json_files()
        if not seeds:
            logger.info("Seeds not found, stopping...")
            return

        logger.info("Starting to seed database!")
        for table in self.local_metadata.sorted_tables:
            if table.name not in seeds or table.name in self.exclude_list:
                logger.warning(
                    f"'{table.name}' not found inside seeds object or it was excluded."
                )
                continue

            sorted_rows = sorted(
                seeds[table.name], key=lambda x: x.get("id", float("inf"))
            )
            for row in sorted_rows:
                if table.name == "auth_user":
                    row["password"] = hash_password(row["password"])

                self.save_record(table.name, row)
            logger.info(f"Inserted data from JSON into '{table.name}' table.")

        self._reset_sequences()

    def _reset_sequences(self) -> None:
        """Reset all identity sequences to max(id) + 1 after seeding with explicit IDs."""
        with self.engine.begin() as conn:
            for table in self.local_metadata.sorted_tables:
                if table.name in self.exclude_list:
                    continue
                if "id" in table.c:
                    conn.execute(
                        text(  # nosec: B608 — table.name from SQLAlchemy metadata, not user input
                            f"SELECT setval(pg_get_serial_sequence('{table.name}', 'id'), "
                            f'COALESCE((SELECT max(id) FROM "{table.name}"), 0) + 1, false)'
                        )
                    )
        logger.info("Reset all identity sequences after seeding.")

    def seed(self):
        """Seed the database using JSON files if available."""

        if not self.seeds_path:
            logger.warning("No seeds path provided, skipping JSON seeding.")
            return

        self.seed_from_json()

    def seed_and_generate(self):
        """Seed the database using JSON files and then generate fake data."""

        self.seed()
        self.generate()


def _main():
    """Main function to run the seeder."""

    parser = argparse.ArgumentParser(description="Seed the database with data.")
    parser.add_argument(
        "--seeds-path",
        type=str,
        help="Path to the seeds directory",
    )
    parser.add_argument(
        "--number-of-records",
        type=int,
        default=10,
        help="Number of fake records to generate per table",
    )
    parser.add_argument(
        "--exclude-list",
        nargs="+",
        help="List of tables to exclude from seeding",
    )
    parser.add_argument(
        "--silent-error",
        action="store_true",
        help="Silently handle errors instead of raising them",
    )
    parser.add_argument(
        "--json-only",
        action="store_true",
        help="Only seed from JSON files, skip random data generation",
    )

    args = parser.parse_args()

    seeder = DataSeeder(
        seeds_path=args.seeds_path,
        number_of_records=args.number_of_records,
        exclude_list=args.exclude_list,
        silent_error=args.silent_error,
    )

    if args.json_only:
        seeder.seed()
    else:
        seeder.seed_and_generate()


if __name__ == "__main__":
    _main()
