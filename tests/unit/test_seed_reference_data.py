import uuid
from unittest.mock import MagicMock

from sqlalchemy.orm import Session

from pulseflow.agents.classification import CATEGORIES
from pulseflow.database import seed_reference_data as seed
from pulseflow.database.models.hospital import Category, Department, Location, Role
from pulseflow.database.seed_reference_data import (
    SeedPlan,
    apply_seed_plan,
    build_seed_plan,
    seed_reference_data,
)


def plan_for(roles=(), departments=(), categories=(), locations=()):
    return build_seed_plan(roles, departments, categories, locations)


def test_every_classifier_category_has_a_default_department_entry():
    assert set(seed.CATEGORY_DEFAULT_DEPARTMENTS) == set(CATEGORIES)


def test_default_departments_are_all_seeded_departments():
    for department in seed.CATEGORY_DEFAULT_DEPARTMENTS.values():
        assert department is None or department in seed.DEPARTMENTS


def test_empty_database_gets_everything():
    plan = plan_for()

    assert plan.roles == ["admin", "support", "requester"]
    assert plan.departments == list(seed.DEPARTMENTS)
    assert [name for name, _ in plan.categories] == list(CATEGORIES)
    assert plan.locations == list(seed.LOCATIONS)
    assert plan.warnings == []
    assert not plan.is_empty


def test_category_default_departments_are_planned():
    defaults = dict(plan_for().categories)

    assert defaults["Network"] == "IT Support"
    assert defaults["Billing"] is None


def test_fully_seeded_database_has_nothing_to_do():
    plan = plan_for(
        roles=seed.ROLES,
        departments=seed.DEPARTMENTS,
        categories=CATEGORIES,
        locations=seed.LOCATIONS,
    )

    assert plan.is_empty
    assert plan.warnings == []


def test_only_missing_rows_are_planned():
    plan = plan_for(
        roles={"admin"},
        departments={"IT Support"},
        categories={"Network", "Billing"},
        locations={"Radiology"},
    )

    assert plan.roles == ["support", "requester"]
    assert plan.departments == ["IT Security"]
    assert "Network" not in [name for name, _ in plan.categories]
    assert "Billing" not in [name for name, _ in plan.categories]
    assert "Software Failure" in [name for name, _ in plan.categories]
    assert "Radiology" not in plan.locations


def test_case_only_difference_is_not_duplicated_but_warns():
    plan = plan_for(categories={"network"})

    assert "Network" not in [name for name, _ in plan.categories]
    assert any(
        "'network'" in warning and "'Network'" in warning for warning in plan.warnings
    )


def test_unrelated_existing_categories_are_reported():
    plan = plan_for(categories={"Hardware Fault", "Network"})

    [warning] = [w for w in plan.warnings if "never suggest" in w]
    assert "'Hardware Fault'" in warning
    assert "'Network'" not in warning


def test_a_plan_with_only_warnings_has_nothing_to_create():
    plan = SeedPlan(warnings=["something"])

    assert plan.is_empty


def test_apply_adds_rows_and_resolves_default_department_ids():
    session = MagicMock(spec=Session)
    it_support_id = uuid.uuid4()
    session.execute.return_value.all.return_value = [("IT Support", it_support_id)]
    plan = SeedPlan(
        roles=["admin"],
        departments=["IT Support"],
        categories=[("Network", "IT Support"), ("Billing", None)],
        locations=["Radiology"],
    )

    apply_seed_plan(session, plan)

    added = [call.args[0] for call in session.add.call_args_list]
    assert [type(obj) for obj in added] == [
        Role,
        Department,
        Category,
        Category,
        Location,
    ]
    network, billing = added[2], added[3]
    assert network.name == "Network"
    assert network.default_department_id == it_support_id
    assert billing.default_department_id is None
    assert session.flush.call_count == 2


def test_apply_with_unknown_default_department_leaves_it_empty():
    session = MagicMock(spec=Session)
    session.execute.return_value.all.return_value = []

    apply_seed_plan(session, SeedPlan(categories=[("Network", "Missing Dept")]))

    [category] = [call.args[0] for call in session.add.call_args_list]
    assert category.default_department_id is None


def test_seed_reference_data_reads_existing_rows_then_applies():
    session = MagicMock(spec=Session)
    session.scalars.return_value.all.side_effect = [
        ["admin", "support", "requester"],
        ["IT Support", "IT Security"],
        list(CATEGORIES),
        list(seed.LOCATIONS),
    ]

    plan = seed_reference_data(session)

    assert plan.is_empty
    session.add.assert_not_called()