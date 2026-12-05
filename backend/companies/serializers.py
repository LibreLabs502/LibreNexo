from rest_framework import serializers

from companies.models import Company

class CompanieSerializer(serializers.ModelSerializer):
    class Meta:
        model = Company
        fields = ["id", "name", "nit", "phone", "address", "currency", "is_active", "created_at", "updated_at"]
        read_only_fields = ["id", "created_at", "updated_at"]
