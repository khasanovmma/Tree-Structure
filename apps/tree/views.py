from django.db.models import QuerySet
from django.http import JsonResponse
from django.views import generic

from apps.tree.models import Organization
from apps.tree.services import get_organization_page


class OrganizationView(generic.ListView):
    template_name = "tree/tree_structure.html"
    context_object_name = "organizations"

    def get_queryset(self) -> QuerySet[Organization]:
        return Organization.objects.root_nodes().order_by("name")


def organization_detail(request, pk):
    return JsonResponse(get_organization_page(pk, request.GET.get("page", 1)))
