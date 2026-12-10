from django.db import models
from companies.models import Company

class Contact(models.Model):
    class ContactType(models.TextChoices):
        customer = "CUSTOMER"
        supplier = "SUPPLIER"
        both = "BOTH", "Customer and Supplier"

    company = models.ForeignKey(Company, on_delete=models.CASCADE, related_name="contacts")
    full_name = models.CharField(max_length=200)
    nit = models.CharField(max_length=20, blank=True)
    phone_number = models.CharField(max_length=20)
    email = models.EmailField(blank=True, null=True)
    address = models.TextField(blank=True)
    role = models.CharField(max_length=20, choices=ContactType, default=ContactType.customer)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["id", "-created_at"]
        verbose_name = "Contact"
        verbose_name_plural = "Contacts"
    
    def __str__(self):
        return f"Contact {self.full_name} - {self.role}"