from math import ceil

from django.db.models import Count
from django.http import Http404
from django.shortcuts import get_object_or_404

from apps.tree.api.serializers import EmployeeSerializer, OrganizationNodeSerializer
from apps.tree.models import Organization

EMPLOYEES_PAGE_SIZE = 50


def get_organization_page(pk: int, page=1, page_size: int = EMPLOYEES_PAGE_SIZE) -> dict:
    """Подразделение: дочерние узлы и страница сотрудников.

    Число SQL-запросов не зависит от размера дерева и отдела — не больше трёх:
    1) подразделение вместе с количеством сотрудников (annotate + Count);
    2) дочерние подразделения (has_children считается по lft/rght MPTT без запросов);
    3) страница сотрудников (LIMIT/OFFSET по индексу organization + full_name).
    """
    organization = get_object_or_404(
        Organization.objects.annotate(employees_count=Count("employees")), pk=pk
    )

    try:
        page_number = int(page)
    except (TypeError, ValueError) as exc:
        raise Http404("Некорректный номер страницы") from exc

    total = organization.employees_count
    pages = max(1, ceil(total / page_size))
    if not 1 <= page_number <= pages:
        raise Http404("Страница вне диапазона")

    children = organization.get_children().order_by("name")
    start = (page_number - 1) * page_size
    end = start + page_size
    employees = organization.employees.all()[start:end] if total else []

    return {
        "id": organization.pk,
        "name": organization.name,
        "children": OrganizationNodeSerializer(children, many=True).data,
        "employees": {
            "count": total,
            "page": page_number,
            "pages": pages,
            "next_page": page_number + 1 if page_number < pages else None,
            "results": EmployeeSerializer(employees, many=True).data,
        },
    }
