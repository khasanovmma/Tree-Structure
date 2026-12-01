import time

from django.core.management.base import BaseCommand, CommandError

from apps.tree.models import Employee, Organization
from apps.tree.utils import FakeOrganizationTreeGenerator


class Command(BaseCommand):
    help = "Заполняет БД тестовой оргструктурой и сотрудниками"

    def add_arguments(self, parser):
        parser.add_argument("--levels", type=int, default=5, help="уровней в дереве")
        parser.add_argument(
            "--per-level", type=int, default=5, help="дочерних подразделений у каждого узла"
        )
        parser.add_argument(
            "--employees", type=int, default=50_000, help="всего сотрудников"
        )
        parser.add_argument(
            "--seed", type=int, default=None, help="seed для повторяемых данных"
        )
        parser.add_argument(
            "--clear",
            action="store_true",
            help="удалить существующие данные перед генерацией",
        )

    def handle(self, *args, **options):
        if options["levels"] < 1 or options["per_level"] < 1 or options["employees"] < 0:
            raise CommandError("levels и per-level должны быть >= 1, employees >= 0")

        if options["clear"]:
            Employee.objects.all().delete()
            Organization.objects.all().delete()

        started = time.perf_counter()
        organizations, employees = FakeOrganizationTreeGenerator(
            levels=options["levels"],
            per_level=options["per_level"],
            employees=options["employees"],
            seed=options["seed"],
        ).generate()
        elapsed = time.perf_counter() - started

        self.stdout.write(
            self.style.SUCCESS(
                f"Создано подразделений: {organizations}, сотрудников: {employees} "
                f"за {elapsed:.1f} с"
            )
        )
