from django.db import models
from mptt.models import MPTTModel, TreeForeignKey

from apps.core.models.abstract import CreatedUpdatedAbstractModel


class Organization(MPTTModel, CreatedUpdatedAbstractModel):
    name = models.CharField(max_length=255)
    parent = TreeForeignKey(
        "self", on_delete=models.CASCADE, related_name="children", null=True, blank=True
    )

    def __str__(self) -> str:
        return f"{self.name}"

    @property
    def has_children(self) -> bool:
        # В MPTT у листа rght = lft + 1, поэтому дочерние узлы видны без запроса в БД.
        return not self.is_leaf_node()


class Employee(CreatedUpdatedAbstractModel):
    full_name = models.CharField(max_length=255)
    position = models.CharField(max_length=255)
    hire_date = models.DateField()
    salary = models.PositiveIntegerField()
    organization = models.ForeignKey(
        "tree.Organization", on_delete=models.CASCADE, related_name="employees"
    )

    class Meta:
        ordering = ["full_name", "id"]
        indexes = [
            # Список сотрудников отдела с сортировкой по ФИО читается по индексу,
            # без сортировки всей таблицы.
            models.Index(
                fields=["organization", "full_name"], name="employee_org_name_idx"
            ),
        ]

    def __str__(self):
        return f"{self.full_name}"
