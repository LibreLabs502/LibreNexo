from decimal import Decimal

from django.db import models
from django.db.models import Sum
from django.utils import timezone

from accounts.models import User
from companies.models import Company
from catalog.models import Product, Warehouse
from purchases.models import PurchaseItem


class Lot(models.Model):
    company = models.ForeignKey(
        Company, on_delete=models.CASCADE, related_name="lots"
    )
    product = models.ForeignKey(
        Product, on_delete=models.PROTECT, related_name="lots"
    )
    warehouse = models.ForeignKey(
        Warehouse, on_delete=models.PROTECT, related_name="lots"
    )
    purchase_item = models.ForeignKey(
        PurchaseItem,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="lots",
    )
    code = models.CharField(max_length=50, blank=True)
    initial_quantity = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    total_cost = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    sale_price = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    entry_date = models.DateField(default=timezone.localdate)
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-id"]
        verbose_name = "Lot"
        verbose_name_plural = "Lots"

    def __str__(self):
        return f"Lot {self.code or self.id} - {self.product}"

    @property
    def unit_cost(self):
        # Unit cost = total cost divided by initial quantity.
        if self.initial_quantity:
            return self.total_cost / self.initial_quantity
        return Decimal("0")

    @property
    def current_quantity(self):
        # Current stock is the sum of all movements (inbound positive,
        # outbound negative, adjustments signed). Never stored separately,
        # so movements remain the single source of truth.
        total = self.movements.aggregate(total=Sum("quantity"))["total"]
        return total if total is not None else Decimal("0")


class InventoryMovement(models.Model):
    class MovementType(models.TextChoices):
        INBOUND = "INBOUND", "Inbound"
        OUTBOUND = "OUTBOUND", "Outbound"
        ADJUSTMENT = "ADJUSTMENT", "Adjustment"

    lot = models.ForeignKey(
        Lot, on_delete=models.CASCADE, related_name="movements"
    )
    sale_item = models.ForeignKey(
        "sales.SaleItem",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="inventory_movements",
    )
    created_by = models.ForeignKey(
        User, on_delete=models.PROTECT, related_name="inventory_movements"
    )
    type = models.CharField(max_length=20, choices=MovementType.choices)
    # Positive for inbound, negative for outbound; adjustments are signed.
    quantity = models.DecimalField(max_digits=12, decimal_places=2)
    date = models.DateTimeField(default=timezone.now)
    reason = models.CharField(max_length=255, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-id"]
        verbose_name = "Inventory movement"
        verbose_name_plural = "Inventory movements"

    def __str__(self):
        return f"{self.type} {self.quantity} - {self.lot}"
