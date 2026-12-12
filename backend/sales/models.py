from django.db import models
from django.utils import timezone

from accounts.models import User
from companies.models import Company
from contacts.models import Contact
from catalog.models import Product, Warehouse
from quotations.models import Quotation
from inventory.models import Lot


class Sale(models.Model):
    class Status(models.TextChoices):
        DRAFT = "DRAFT", "Draft"
        CONFIRMED = "CONFIRMED", "Confirmed"
        DELIVERED = "DELIVERED", "Delivered"
        CANCELLED = "CANCELLED", "Cancelled"

    company = models.ForeignKey(
        Company, on_delete=models.CASCADE, related_name="sales"
    )
    customer = models.ForeignKey(
        Contact, on_delete=models.PROTECT, null=True, blank=True, related_name="sales"
    )
    quotation = models.ForeignKey(
        Quotation, on_delete=models.SET_NULL, null=True, blank=True, related_name="sales"
    )
    warehouse = models.ForeignKey(
        Warehouse, on_delete=models.PROTECT, related_name="sales"
    )
    created_by = models.ForeignKey(
        User, on_delete=models.PROTECT, related_name="sales"
    )
    number = models.CharField(max_length=20, blank=True)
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
        verbose_name = "Sale"
        verbose_name_plural = "Sales"

    def __str__(self):
        return f"Sale {self.number or self.id}"

    def save(self, *args, **kwargs):
        if not self.number:
            last = Sale.objects.filter(company=self.company).order_by("-id").first()
            next_number = (last.id + 1) if last else 1
            self.number = f"VEN-{next_number:04d}"
        super().save(*args, **kwargs)


class SaleItem(models.Model):
    sale = models.ForeignKey(Sale, on_delete=models.CASCADE, related_name="items")
    product = models.ForeignKey(
        Product, on_delete=models.PROTECT, related_name="sale_items"
    )
    lot = models.ForeignKey(Lot, on_delete=models.PROTECT, related_name="sale_items")
    description = models.CharField(max_length=255, blank=True)
    quantity = models.DecimalField(max_digits=12, decimal_places=2)
    unit_price = models.DecimalField(max_digits=12, decimal_places=2)
    subtotal = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["id"]
        verbose_name = "Sale item"
        verbose_name_plural = "Sale items"

    def __str__(self):
        return f"{self.product} x {self.quantity}"
