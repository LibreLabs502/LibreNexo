from django.db import transaction

from .models import Lot, InventoryMovement


@transaction.atomic
def receive_purchase(purchase, user):
    """Register the inbound stock for a received purchase.

    This is the single operation that records a purchase's inbound stock.
    It is idempotent: a lot is created only once per purchase item, so calling
    it again (e.g. saving the purchase twice) never duplicates stock.
    """
    lots = []
    for item in purchase.items.all():
        if Lot.objects.filter(purchase_item=item).exists():
            continue
        lot = Lot.objects.create(
            company=purchase.company,
            product=item.product,
            warehouse=purchase.warehouse,
            purchase_item=item,
            initial_quantity=item.quantity,
            total_cost=item.subtotal,
            sale_price=item.product.sale_price,
            entry_date=purchase.date,
            notes=f"Purchase {purchase.number}",
        )
        InventoryMovement.objects.create(
            lot=lot,
            created_by=user,
            type=InventoryMovement.MovementType.INBOUND,
            quantity=item.quantity,
            reason=f"Purchase {purchase.number} received",
        )
        lots.append(lot)
    return lots
