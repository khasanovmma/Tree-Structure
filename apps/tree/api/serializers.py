from rest_framework import serializers

from apps.tree.models import Employee, Organization


class OrganizationNodeSerializer(serializers.ModelSerializer):
    has_children = serializers.BooleanField(read_only=True)

    class Meta:
        model = Organization
        fields = ["id", "name", "has_children"]


class EmployeeSerializer(serializers.ModelSerializer):
    class Meta:
        model = Employee
        fields = ["id", "full_name", "position", "hire_date", "salary"]
