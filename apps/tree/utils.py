from django.db import transaction
from faker import Faker

from apps.tree.models import Employee, Organization


class FakeOrganizationTreeGenerator:
    """Генерирует оргструктуру и сотрудников пачками (bulk_create).

    Подразделения вставляются по уровням одним запросом на уровень, поля MPTT
    (lft/rght/tree_id/level) пересчитываются одним rebuild() в конце.
    Сотрудники вставляются пачками по batch_size.
    """

    def __init__(
        self,
        levels: int = 5,
        per_level: int = 5,
        employees: int = 50_000,
        seed: int | None = None,
        batch_size: int = 5_000,
    ):
        self.levels = levels
        self.per_level = per_level
        self.employees = employees
        self.batch_size = batch_size
        self.fake = Faker("ru_RU")
        if seed is not None:
            self.fake.seed_instance(seed)

    @transaction.atomic
    def generate(self) -> tuple[int, int]:
        organizations = self._create_organizations()
        employees = self._create_employees([org.pk for org in organizations])
        return len(organizations), employees

    def _create_organizations(self) -> list[Organization]:
        created: list[Organization] = []
        parents: list[Organization | None] = [None]
        for _ in range(self.levels):
            level = Organization.objects.bulk_create(
                Organization(
                    name=self.fake.company(),
                    parent=parent,
                    # Временные значения: настоящие поля дерева посчитает rebuild().
                    lft=0,
                    rght=0,
                    tree_id=0,
                    level=0,
                )
                for parent in parents
                for _ in range(self.per_level)
            )
            created.extend(level)
            parents = level
        Organization.objects.rebuild()
        return created

    def _create_employees(self, organization_ids: list[int]) -> int:
        created = 0
        while created < self.employees:
            size = min(self.batch_size, self.employees - created)
            Employee.objects.bulk_create(
                Employee(
                    full_name=self.fake.name(),
                    position=self.fake.job(),
                    hire_date=self.fake.date_between(start_date="-25y", end_date="today"),
                    salary=self.fake.random_int(50_000, 500_000),
                    organization_id=self.fake.random.choice(organization_ids),
                )
                for _ in range(size)
            )
            created += size
        return created
