from datetime import date
from io import StringIO

from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import TestCase
from django.urls import reverse

from apps.tree.models import Employee, Organization
from apps.tree.services import EMPLOYEES_PAGE_SIZE


def make_employees(organization, count, prefix="Сотрудник"):
    Employee.objects.bulk_create(
        Employee(
            full_name=f"{prefix} {i:04d}",
            position="Инженер",
            hire_date=date(2020, 1, 1),
            salary=100_000,
            organization=organization,
        )
        for i in range(count)
    )


class OrganizationTreeViewTests(TestCase):
    def test_all_root_departments_are_listed(self):
        for name in ("Альфа", "Бета", "Гамма"):
            Organization.objects.create(name=name)

        response = self.client.get(reverse("organization"))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            [org.name for org in response.context["organizations"]],
            ["Альфа", "Бета", "Гамма"],
        )

    def test_root_list_uses_one_query(self):
        for i in range(10):
            Organization.objects.create(name=f"Корень {i}")

        with self.assertNumQueries(1):
            self.client.get(reverse("organization"))


class OrganizationDetailTests(TestCase):
    def setUp(self):
        self.root = Organization.objects.create(name="Головной офис")
        self.branch = Organization.objects.create(name="Бэкенд", parent=self.root)
        self.leaf = Organization.objects.create(name="Платформа", parent=self.branch)

    def get(self, organization, **params):
        return self.client.get(
            reverse("organization_detail", args=[organization.pk]), params
        )

    def test_returns_children_with_has_children_flag(self):
        Organization.objects.create(name="Аналитика", parent=self.root)
        self.root.refresh_from_db()

        data = self.get(self.root).json()

        self.assertEqual(
            data["children"],
            [
                {
                    "id": data["children"][0]["id"],
                    "name": "Аналитика",
                    "has_children": False,
                },
                {"id": self.branch.pk, "name": "Бэкенд", "has_children": True},
            ],
        )

    def test_returns_employees_of_department(self):
        make_employees(self.leaf, 3)

        employees = self.get(self.leaf).json()["employees"]

        self.assertEqual(employees["count"], 3)
        self.assertEqual(
            [e["full_name"] for e in employees["results"]],
            ["Сотрудник 0000", "Сотрудник 0001", "Сотрудник 0002"],
        )
        self.assertIsNone(employees["next_page"])

    def test_employees_are_paginated(self):
        make_employees(self.leaf, EMPLOYEES_PAGE_SIZE * 2 + 20)

        first = self.get(self.leaf).json()["employees"]
        last = self.get(self.leaf, page=3).json()["employees"]

        self.assertEqual(len(first["results"]), EMPLOYEES_PAGE_SIZE)
        self.assertEqual((first["page"], first["pages"], first["next_page"]), (1, 3, 2))
        self.assertEqual(len(last["results"]), 20)
        self.assertIsNone(last["next_page"])

    def test_query_count_does_not_depend_on_tree_or_department_size(self):
        for i in range(30):
            Organization.objects.create(name=f"Отдел {i:02d}", parent=self.branch)
        make_employees(self.branch, 500)
        self.branch.refresh_from_db()

        with self.assertNumQueries(3):
            response = self.get(self.branch)

        self.assertEqual(len(response.json()["children"]), 31)

    def test_leaf_department_skips_children_query(self):
        make_employees(self.leaf, 5)

        with self.assertNumQueries(2):
            self.get(self.leaf)

    def test_missing_department_returns_404(self):
        response = self.client.get(reverse("organization_detail", args=[999_999]))

        self.assertEqual(response.status_code, 404)

    def test_invalid_page_returns_404(self):
        make_employees(self.leaf, 5)

        self.assertEqual(self.get(self.leaf, page="abc").status_code, 404)
        self.assertEqual(self.get(self.leaf, page=2).status_code, 404)


class GenerateFakeDataCommandTests(TestCase):
    def test_builds_consistent_tree_and_employees(self):
        call_command(
            "generate_fake_data",
            levels=3,
            per_level=2,
            employees=40,
            seed=1,
            stdout=StringIO(),
        )

        self.assertEqual(Organization.objects.count(), 2 + 4 + 8)
        self.assertEqual(Employee.objects.count(), 40)
        for root in Organization.objects.root_nodes():
            self.assertEqual(root.get_descendant_count(), 6)
            self.assertEqual(
                sorted(set(root.get_descendants().values_list("level", flat=True))), [1, 2]
            )

    def test_clear_replaces_existing_data(self):
        call_command(
            "generate_fake_data", levels=1, per_level=3, employees=5, stdout=StringIO()
        )
        call_command(
            "generate_fake_data",
            levels=1,
            per_level=2,
            employees=4,
            clear=True,
            stdout=StringIO(),
        )

        self.assertEqual(Organization.objects.count(), 2)
        self.assertEqual(Employee.objects.count(), 4)

    def test_rejects_invalid_arguments(self):
        with self.assertRaises(CommandError):
            call_command("generate_fake_data", levels=0, stdout=StringIO())
