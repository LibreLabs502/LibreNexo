from django.db import transaction
from rest_framework.exceptions import ValidationError

from inventory.models import InventoryMovement


@transaction.atomic
def deliver_sale(sale, user):
    """Register the outbound stock for a delivered sale.

    Outbound stock is only recorded when the sale is delivered (a draft or a
    confirmed sale does not deduct stock). Idempotent: one outbound movement
    per sale item, so repeated calls never deduct twice. Runs in a transaction
    so a stock error aborts the whole delivery.
    """
    for item in sale.items.all():
        if InventoryMovement.objects.filter(sale_item=item).exists():
            continue
        lot = item.lot
        if lot.current_quantity < item.quantity:
            raise ValidationError(
                {"items": f"Insufficient stock for {item.product}."}
            )
        InventoryMovement.objects.create(
            lot=lot,
            sale_item=item,
            created_by=user,
            type=InventoryMovement.MovementType.OUTBOUND,
            quantity=-item.quantity,
            reason=f"Sale {sale.number} delivered",
        )
