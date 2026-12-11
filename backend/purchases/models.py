from django.db import models
from django.utils import timezone

from accounts.models import User
from companies.models import Company
from contacts.models import Contact
from catalog.models import Product, Warehouse


class Purchase(models.Model):
    class Status(models.TextChoices):
        DRAFT = "DRAFT", "Draft"
        RECEIVED = "RECEIVED", "Received"
        CANCELLED = "CANCELLED", "Cancelled"

    company = models.ForeignKey(
        Company, on_delete=models.CASCADE, related_name="purchases"
    )
    supplier = models.ForeignKey(
        Contact, on_delete=models.PROTECT, related_name="purchases"
    )
    warehouse = models.ForeignKey(
        Warehouse, on_delete=models.PROTECT, related_name="purchases"
    )
    created_by = models.ForeignKey(
        User, on_delete=models.PROTECT, related_name="purchases"
    )
    number = models.CharField(max_length=20, blank=True)
    supplier_reference = models.CharField(max_length=50, blank=True)
    date = models.DateField(default=timezone.localdate)
    status = models.CharField(
        max_length=20, choices=Status.choices, default=Status.DRAFT
    )
    notes = models.TextField(blank=True)
    total = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-id"]
        verbose_name = "Purchase"
        verbose_name_plural = "Purchases"

    def __str__(self):
        return f"Purchase {self.number or self.id} - {self.supplier}"

    def save(self, *args, **kwargs):
        if not self.number:
            last = (
                Purchase.objects.filter(company=self.company).order_by("-id").first()
            )
            next_number = (last.id + 1) if last else 1
            self.number = f"COM-{next_number:04d}"
        super().save(*args, **kwargs)


class PurchaseItem(models.Model):
    purchase = models.ForeignKey(
        Purchase, on_delete=models.CASCADE, related_name="items"
    )
    product = models.ForeignKey(
        Product, on_delete=models.PROTECT, related_name="purchase_items"
    )
    description = models.CharField(max_length=255, blank=True)
    quantity = models.DecimalField(max_digits=12, decimal_places=2)
    unit_cost = models.DecimalField(max_digits=12, decimal_places=2)
    subtotal = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["id"]
        verbose_name = "Purchase item"
        verbose_name_plural = "Purchase items"

    def __str__(self):
        return f"{self.product} x {self.quantity}"
