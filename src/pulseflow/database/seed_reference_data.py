"""Seed the reference data the API and the AI pipeline depend on.

Run once after ``alembic upgrade head`` (safe to run again, it only adds what
is missing and never changes or deletes existing rows):

    python -m pulseflow.database.seed_reference_data

What it creates
- roles: admin, support, requester
- departments: the ones the knowledge base documents belong to
- categories: exactly the categories the AI classifier can return. The
  classifier's answer is matched to ``categories.name`` by exact text, so a
  category that is missing (or spelled differently) means the AI suggestion
  arrives without a category.
- locations: a small editable sample list for the "location" dropdown

Edit the constants below to match your hospital before running.
"""

from collections.abc import Collection
from dataclasses import dataclass, field

from sqlalchemy import select
from sqlalchemy.orm import Session

import pulseflow.database.models  # noqa: F401
from pulseflow.agents.classification import CATEGORIES
from pulseflow.core.database import get_engine
from pulseflow.database.models.hospital import (
    Category,
    Department,
    Location,
    Role,
)

ROLES = ("admin", "support", "requester")

DEPARTMENTS = ("IT Support", "IT Security")

# Category -> default department (None = no default). Only used when the
# category is created here; existing categories are never modified.
CATEGORY_DEFAULT_DEPARTMENTS: dict[str, str | None] = {
    "Software Failure": "IT Support",
    "Network": "IT Support",
    "Access/Permissions": "IT Support",
    "Facilities": None,
    "Medical Equipment Failure": None,
    "Billing": None,
}

LOCATIONS = (
    "Emergency Department",
    "Intensive Care Unit",
    "Outpatient Clinics",
    "Radiology",
    "Laboratory",
    "Pharmacy",
    "Reception",
    "Server Room",
)


@dataclass
class SeedPlan:
    roles: list[str] = field(default_factory=list)
    departments: list[str] = field(default_factory=list)
    # (category name, default department name or None)
    categories: list[tuple[str, str | None]] = field(default_factory=list)
    locations: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)

    @property
    def is_empty(self) -> bool:
        return not (self.roles or self.departments or self.categories or self.locations)


def _missing(wanted: Collection[str], existing: Collection[str]) -> list[str]:
    return [name for name in wanted if name not in existing]


def build_seed_plan(
    existing_roles: Collection[str],
    existing_departments: Collection[str],
    existing_categories: Collection[str],
    existing_locations: Collection[str],
    *,
    category_names: Collection[str] = CATEGORIES,
) -> SeedPlan:
    """Decide what is missing. Pure function: no database access."""

    plan = SeedPlan(
        roles=_missing(ROLES, existing_roles),
        departments=_missing(DEPARTMENTS, existing_departments),
        locations=_missing(LOCATIONS, existing_locations),
    )

    existing_by_folded = {name.casefold(): name for name in existing_categories}

    for name in category_names:
        if name in existing_categories:
            continue

        lookalike = existing_by_folded.get(name.casefold())

        if lookalike is not None:
            plan.warnings.append(
                f"Category {name!r} was not created because {lookalike!r} already "
                f"exists. The AI matches category names exactly, so rename "
                f"{lookalike!r} to {name!r}, or its suggestions will have no "
                "category."
            )
            continue

        plan.categories.append((name, CATEGORY_DEFAULT_DEPARTMENTS.get(name)))

    classifier_folded = {name.casefold() for name in category_names}
    unused = sorted(
        name for name in existing_categories if name.casefold() not in classifier_folded
    )

    if unused:
        plan.warnings.append(
            "Existing categories the AI classifier will never suggest: "
            + ", ".join(repr(name) for name in unused)
            + "."
        )

    return plan


def apply_seed_plan(session: Session, plan: SeedPlan) -> None:
    for name in plan.roles:
        session.add(Role(name=name))

    for name in plan.departments:
        session.add(Department(name=name))

    session.flush()

    department_ids = dict(session.execute(select(Department.name, Department.id)).all())

    for name, department_name in plan.categories:
        session.add(
            Category(
                name=name,
                default_department_id=(
                    department_ids.get(department_name) if department_name else None
                ),
            )
        )

    for name in plan.locations:
        session.add(Location(name=name))

    session.flush()


def seed_reference_data(session: Session) -> SeedPlan:
    plan = build_seed_plan(
        existing_roles=set(session.scalars(select(Role.name)).all()),
        existing_departments=set(session.scalars(select(Department.name)).all()),
        existing_categories=set(session.scalars(select(Category.name)).all()),
        existing_locations=set(session.scalars(select(Location.name)).all()),
    )
    apply_seed_plan(session, plan)

    return plan


def main() -> None:
    engine = get_engine()

    try:
        with Session(engine) as session:
            with session.begin():
                plan = seed_reference_data(session)

        if plan.is_empty:
            print("Nothing to seed: all reference data already exists.")
        else:
            print(f"Created roles:       {', '.join(plan.roles) or '-'}")
            print(f"Created departments: {', '.join(plan.departments) or '-'}")
            print(
                "Created categories:  "
                + (", ".join(name for name, _ in plan.categories) or "-")
            )
            print(f"Created locations:   {', '.join(plan.locations) or '-'}")

        for warning in plan.warnings:
            print(f"WARNING: {warning}")

    finally:
        engine.dispose()


if __name__ == "__main__":
    main()