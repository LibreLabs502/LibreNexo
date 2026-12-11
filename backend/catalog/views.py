from rest_framework import viewsets
from rest_framework.exceptions import PermissionDenied
from rest_framework.permissions import IsAuthenticated

from companies.models import Membership
from .models import Category, Product, Warehouse
from .serializers import CategorySerializer, ProductSerializer, WarehouseSerializer


class CompanyScopedViewSet(viewsets.ModelViewSet):
    """ModelViewSet that isolates data by the companies the user belongs to."""

    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return self.queryset.filter(
            company__membership__user=self.request.user
        ).distinct()

    def _user_company_ids(self):
        return set(
            Membership.objects.filter(user=self.request.user).values_list(
                "company_id", flat=True
            )
        )

    def _company_id_from(self, validated_data, instance=None):
        company = validated_data.get("company")
        if company is None and instance is not None:
            company = instance.company
        if company is None:
            return None
        return company.pk if hasattr(company, "pk") else company

    def perform_create(self, serializer):
        company_id = self._company_id_from(serializer.validated_data)
        if company_id not in self._user_company_ids():
            raise PermissionDenied("You are not a member of the given company.")
        serializer.save()

    def perform_update(self, serializer):
        company_id = self._company_id_from(
            serializer.validated_data, serializer.instance
        )
        if company_id not in self._user_company_ids():
            raise PermissionDenied("You are not a member of the given company.")
        serializer.save()


class CategoryView(CompanyScopedViewSet):
    queryset = Category.objects.all()
    serializer_class = CategorySerializer


class ProductView(CompanyScopedViewSet):
    queryset = Product.objects.all()
    serializer_class = ProductSerializer


class WarehouseView(CompanyScopedViewSet):
    queryset = Warehouse.objects.all()
    serializer_class = WarehouseSerializer
