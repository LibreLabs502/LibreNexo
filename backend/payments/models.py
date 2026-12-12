from django.db import models
from django.utils import timezone

from accounts.models import User
from companies.models import Company
from sales.models import Sale
from purchases.models import Purchase


class Payment(models.Model):
    class PaymentType(models.TextChoices):
        PAYMENT = "PAYMENT", "Payment"
        REFUND = "REFUND", "Refund"

    class Method(models.TextChoices):
        CASH = "CASH", "Cash"
        TRANSFER = "TRANSFER", "Transfer"
        CARD = "CARD", "Card"
        OTHER = "OTHER", "Other"

    class Status(models.TextChoices):
        RECORDED = "RECORDED", "Recorded"
        VOIDED = "VOIDED", "Voided"

    company = models.ForeignKey(
        Company, on_delete=models.CASCADE, related_name="payments"
    )
    sale = models.ForeignKey(
        Sale, on_delete=models.PROTECT, null=True, blank=True, related_name="payments"
    )
    purchase = models.ForeignKey(
        Purchase, on_delete=models.PROTECT, null=True, blank=True, related_name="payments"
    )
    created_by = models.ForeignKey(
        User, on_delete=models.PROTECT, related_name="payments"
    )
    type = models.CharField(
        max_length=20, choices=PaymentType.choices, default=PaymentType.PAYMENT
    )
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    method = models.CharField(
        max_length=20, choices=Method.choices, default=Method.CASH
    )
    date = models.DateField(default=timezone.localdate)
    reference = models.CharField(max_length=100, blank=True)
    status = models.CharField(
        max_length=20, choices=Status.choices, default=Status.RECORDED
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-id"]
        verbose_name = "Payment"
        verbose_name_plural = "Payments"

    def __str__(self):
        target = self.sale or self.purchase
        return f"{self.type} {self.amount} - {target}"
