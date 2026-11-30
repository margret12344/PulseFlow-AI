import os

import pytest
from sqlalchemy import create_engine, select
from sqlalchemy.engine import make_url
from sqlalchemy.orm import Session

from pulseflow.agents.classification import CATEGORIES
from pulseflow.core.database import get_database_url
from pulseflow.database import seed_reference_data as seed
from pulseflow.database.models.hospital import Category, Department, Location, Role


@pytest.fixture
def session():
    configured_url = os.getenv("TEST_DATABASE_URL")

    if not configured_url:
        pytest.skip("TEST_DATABASE_URL is required for PostgreSQL integration tests.")

    test_url = make_url(configured_url)
    application_url = make_url(get_database_url())

    if (
        test_url.get_backend_name() != "postgresql"
        or test_url.database != "pulseflow_test"
        or test_url.database == application_url.database
    ):
        pytest.fail("Use a separate PostgreSQL database named pulseflow_test.")

    engine = create_engine(test_url)

    try:
        with engine.connect() as connection:
            transaction = connection.begin()
            db = Session(
                bind=connection,
                expire_on_commit=False,
                join_transaction_mode="create_savepoint",
            )

            try:
                yield db
            finally:
                db.close()
                transaction.rollback()
    finally:
        engine.dispose()


def names(session, column):
    return set(session.scalars(select(column)).all())


@pytest.mark.integration
def test_seed_creates_everything_and_is_idempotent(session):
    first = seed.seed_reference_data(session)
    session.flush()

    assert not first.is_empty
    assert names(session, Role.name) >= set(seed.ROLES)
    assert names(session, Department.name) >= set(seed.DEPARTMENTS)
    assert names(session, Category.name) >= set(CATEGORIES)
    assert names(session, Location.name) >= set(seed.LOCATIONS)

    network = session.scalar(select(Category).where(Category.name == "Network"))
    it_support = session.scalar(
        select(Department).where(Department.name == "IT Support")
    )
    assert network.default_department_id == it_support.id

    second = seed.seed_reference_data(session)

    assert second.is_empty
    assert second.warnings == [w for w in second.warnings if "never suggest" in w]