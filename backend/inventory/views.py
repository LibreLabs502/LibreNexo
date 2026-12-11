from rest_framework import mixins, viewsets
from rest_framework.exceptions import PermissionDenied
from rest_framework.permissions import IsAuthenticated

from companies.models import Membership
from .models import Lot, InventoryMovement
from .serializers import LotSerializer, InventoryMovementSerializer


def _user_company_ids(user):
    return set(
        Membership.objects.filter(user=user).values_list("company_id", flat=True)
    )


class LotView(
    mixins.CreateModelMixin,
    mixins.RetrieveModelMixin,
    mixins.UpdateModelMixin,
    mixins.ListModelMixin,
    viewsets.GenericViewSet,
):
    # Lots are never deleted; stock is corrected with movements instead.
    serializer_class = LotSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return Lot.objects.filter(
            company__membership__user=self.request.user
        ).distinct()

    def perform_create(self, serializer):
        company = serializer.validated_data.get("company")
        company_id = company.pk if hasattr(company, "pk") else company
        if company_id not in _user_company_ids(self.request.user):
            raise PermissionDenied("You are not a member of the given company.")
        lot = serializer.save()
        # Record the initial inbound movement so the movements log is the
        # single source of truth for stock.
        if lot.initial_quantity:
            InventoryMovement.objects.create(
                lot=lot,
                created_by=self.request.user,
                type=InventoryMovement.MovementType.INBOUND,
                quantity=lot.initial_quantity,
                reason="Initial stock",
            )


class InventoryMovementView(
    mixins.CreateModelMixin,
    mixins.RetrieveModelMixin,
    mixins.ListModelMixin,
    viewsets.GenericViewSet,
):
    # Movements are kept forever: no update or delete. Corrections are done
    # with compensating movements, never by editing or deleting history.
    serializer_class = InventoryMovementSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return InventoryMovement.objects.filter(
            lot__company__membership__user=self.request.user
        ).distinct()

    def perform_create(self, serializer):
        lot = serializer.validated_data.get("lot")
        if lot.company_id not in _user_company_ids(self.request.user):
            raise PermissionDenied("You are not a member of the given company.")
        # The creator is always taken from the authenticated user.
        serializer.save(created_by=self.request.user)
