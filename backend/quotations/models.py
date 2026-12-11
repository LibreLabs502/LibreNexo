from django.db import models
from django.utils import timezone

from accounts.models import User
from companies.models import Company
from contacts.models import Contact
from catalog.models import Product


class Quotation(models.Model):
    class Status(models.TextChoices):
        DRAFT = "DRAFT", "Draft"
        SENT = "SENT", "Sent"
        ACCEPTED = "ACCEPTED", "Accepted"
        REJECTED = "REJECTED", "Rejected"
        EXPIRED = "EXPIRED", "Expired"

    company = models.ForeignKey(
        Company, on_delete=models.CASCADE, related_name="quotations"
    )
    customer = models.ForeignKey(
        Contact, on_delete=models.PROTECT, related_name="quotations"
    )
    created_by = models.ForeignKey(
        User, on_delete=models.PROTECT, related_name="quotations"
    )
    number = models.CharField(max_length=20, blank=True)
    date = models.DateField(default=timezone.localdate)
    expiration_date = models.DateField(null=True, blank=True)
    status = models.CharField(
        max_length=20, choices=Status.choices, default=Status.DRAFT
    )
    terms = models.TextField(blank=True)
    notes = models.TextField(blank=True)
    total = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-id"]
        verbose_name = "Quotation"
        verbose_name_plural = "Quotations"

    def __str__(self):
        return f"Quotation {self.number or self.id} - {self.customer}"

    def save(self, *args, **kwargs):
        if not self.number:
            last = (
                Quotation.objects.filter(company=self.company)
                .order_by("-id")
                .first()
            )
            next_number = (last.id + 1) if last else 1
            self.number = f"COT-{next_number:04d}"
        super().save(*args, **kwargs)


class QuotationItem(models.Model):
    quotation = models.ForeignKey(
        Quotation, on_delete=models.CASCADE, related_name="items"
    )
    product = models.ForeignKey(
        Product, on_delete=models.PROTECT, related_name="quotation_items"
    )
    description = models.CharField(max_length=255, blank=True)
    quantity = models.DecimalField(max_digits=12, decimal_places=2)
    unit_price = models.DecimalField(max_digits=12, decimal_places=2)
    subtotal = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["id"]
        verbose_name = "Quotation item"
        verbose_name_plural = "Quotation items"

    def __str__(self):
        return f"{self.product} x {self.quantity}"
