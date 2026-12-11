from rest_framework import viewsets
from rest_framework.exceptions import PermissionDenied
from rest_framework.permissions import IsAuthenticated

from companies.models import Membership
from .models import Purchase
from .serializers import PurchaseSerializer


class PurchaseView(viewsets.ModelViewSet):
    serializer_class = PurchaseSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        # A user only sees purchases of the companies they belong to.
        return Purchase.objects.filter(
            company__membership__user=self.request.user
        ).distinct()

    def _user_company_ids(self):
        return set(
            Membership.objects.filter(user=self.request.user).values_list(
                "company_id", flat=True
            )
        )

    def _company_id(self, validated_data, instance=None):
        company = validated_data.get("company")
        if company is None and instance is not None:
            company = instance.company
        if company is None:
            return None
        return company.pk if hasattr(company, "pk") else company

    def perform_create(self, serializer):
        company_id = self._company_id(serializer.validated_data)
        if company_id not in self._user_company_ids():
            raise PermissionDenied("You are not a member of the given company.")
        # The creator is always taken from the authenticated user, never the client.
        serializer.save(created_by=self.request.user)

    def perform_update(self, serializer):
        company_id = self._company_id(serializer.validated_data, serializer.instance)
        if company_id not in self._user_company_ids():
            raise PermissionDenied("You are not a member of the given company.")
        purchase = serializer.save()
        # When a purchase is marked as received, register its inbound stock.
        # receive_purchase is idempotent, so repeated saves never duplicate it.
        if purchase.status == Purchase.Status.RECEIVED:
            from inventory.services import receive_purchase

            receive_purchase(purchase, self.request.user)
